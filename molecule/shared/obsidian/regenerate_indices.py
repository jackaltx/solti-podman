#!/usr/bin/env python3
# SHARED — source: jackaltx/molecule-shared/obsidian/. Edit there, then bin/sync-molecule-shared.sh.
"""Regenerate a collection's Obsidian hub notes from its write-once run records.

Reads   <dir>/runs/*/run-*.md frontmatter (+ <name>-<kind>.md status when present).
        Results come from result_kinds ({name: kind}); older notes: capabilities_tested
        (kind capability) or services_tested (kind service).
Writes  <dir>/README.md, index.md, <Distro>-<major>-Index.md, <Name>-<Kind>.md
Removes hub notes (frontmatter type: index) in <dir> that are no longer generated.
Never touches runs/. Atomic writes (temp + rename) for NFS.

Usage: regenerate_indices.py <obsidian_dir> --collection solti-docker [--prefix docker/]
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import yaml

HEAD = "---\ntype: index\ncollection: {c}\nindex_type: {t}\nlast_updated: {n}\n---\n\n"


def frontmatter(path):
    """Return a note's YAML frontmatter as a dict ({} when missing or unreadable)."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    try:
        data = yaml.safe_load(text[3:end])
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def distro_key(distribution):
    """Map 'Debian 12.15' to 'Debian-12' and 'Rocky Linux 9.6' to 'Rocky-Linux-9'."""
    parts = str(distribution).split()
    if len(parts) < 2:
        return str(distribution).replace(" ", "-") or "Unknown"
    return "-".join(parts[:-1] + [parts[-1].split(".")[0]])


def as_list(value):
    """Accept a YAML list or a '[a, b]' / 'a, b' string; return a list of names."""
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    if value:
        return [s.strip() for s in str(value).strip("[]").split(",") if s.strip()]
    return []


def local_time(ts):
    """Show an ISO timestamp (UTC from the test host) in the controller's local time."""
    try:
        parsed = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return str(ts)
    return parsed.astimezone().strftime("%Y-%m-%d %H:%M")


def icon(status):
    """Status icon for a PASSED/FAILED value."""
    return "✅" if status == "PASSED" else "❌"


def write(path, content):
    """Write atomically: temp file in the same directory, then rename."""
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def run_results(fm):
    """[(name, kind)] tested in a run, from its summary note's frontmatter."""
    kinds = fm.get("result_kinds")
    if isinstance(kinds, dict) and kinds:
        return [(str(n), str(k)) for n, k in kinds.items()]
    return [(n, "capability") for n in as_list(fm.get("capabilities_tested"))] + [
        (n, "service") for n in as_list(fm.get("services_tested"))
    ]


def hub_name(name, kind):
    """Hub note stem for a result: 'Logs-Capability', 'Redis-Service'."""
    return f"{name.capitalize()}-{kind.capitalize()}"


def collect_runs(runs_dir):
    """Read every run's summary note; newest first."""
    runs = []
    for run_dir in sorted(runs_dir.iterdir()):
        summaries = sorted(run_dir.glob("run-*.md")) if run_dir.is_dir() else []
        if not summaries:
            continue
        fm = frontmatter(summaries[0])
        if not fm.get("timestamp"):
            continue
        results = run_results(fm)
        status = str(fm.get("overall_status", "UNKNOWN"))
        res_status = {
            r: str(frontmatter(run_dir / f"{r[0]}-{r[1]}.md").get("status", status))
            for r in results
        }
        runs.append(
            {
                "dir": run_dir.name,
                "note": summaries[0].stem,
                "ts": str(fm["timestamp"]),
                "dist": str(fm.get("distribution", "Unknown")),
                "key": distro_key(fm.get("distribution", "Unknown")),
                "status": status,
                "results": results,
                "res_status": res_status,
            }
        )
    runs.sort(key=lambda r: r["ts"], reverse=True)
    return runs


class Hubs:
    """Writes the hub notes for one collection folder."""

    def __init__(self, base, collection, prefix):
        self.base = base
        self.collection = collection
        self.prefix = prefix
        self.now = datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z")
        self.written = set()
        self.nav = f"[[{prefix}README|← {collection}]] | [[{prefix}index|All runs]]"

    def run_link(self, run, label=None):
        """Wikilink to a run's summary note."""
        return (
            f"[[{self.prefix}runs/{run['dir']}/{run['note']}|{label or run['dist']}]]"
        )

    def emit(self, name, index_type, title, body):
        """Write one hub note with the common header."""
        head = HEAD.format(c=self.collection, t=index_type, n=self.now)
        write(self.base / name, head + f"# {title}\n\n" + "".join(body))
        self.written.add(name)

    def run_line(self, run):
        """One bullet for a run in the chronological and platform indexes."""
        return (
            f"- {icon(run['status'])} {local_time(run['ts'])} — {self.run_link(run)} — "
            f"{', '.join(n for n, _ in run['results'])} — {run['status']}\n"
        )

    def chronological(self, runs):
        """index.md — every run, newest first."""
        body = [self.nav, "\n\n"] + [self.run_line(r) for r in runs]
        self.emit(
            "index.md", "chronological", f"{self.collection} — all test runs", body
        )

    def platforms(self, by_distro):
        """<Distro>-<major>-Index.md per platform."""
        for key, runs in sorted(by_distro.items()):
            body = [self.nav, "\n\n"] + [self.run_line(r) for r in runs]
            title = f"{self.collection} — {key.replace('-', ' ')}"
            self.emit(f"{key}-Index.md", "platform", title, body)

    def results(self, by_result):
        """<Name>-<Kind>.md per result, grouped by platform (capitalized, as notes link it)."""
        for res, runs in sorted(by_result.items()):
            name, kind = res
            body = [self.nav, "\n"]
            groups = {}
            for run in runs:
                groups.setdefault(run["key"], []).append(run)
            for key, group in sorted(groups.items()):
                body.append(f"\n## {key.replace('-', ' ')}\n\n")
                for run in group:
                    status = run["res_status"].get(res, run["status"])
                    link = f"[[{self.prefix}runs/{run['dir']}/{name}-{kind}|{run['dist']}]]"
                    body.append(
                        f"- {icon(status)} {local_time(run['ts'])} — {link} — {status}\n"
                    )
            title = f"{self.collection} — {name} ({kind})"
            self.emit(f"{hub_name(name, kind)}.md", kind, title, body)

    def readme(self, runs, by_distro, by_result):
        """README.md — map of content for the collection."""
        p = self.prefix
        body = [
            "Generated from the write-once records in `runs/`; "
            "regenerated after every molecule run.\n\n",
            f"- **Runs**: {len(runs)} — [[{p}index|all, newest first]]\n",
        ]
        if runs:
            latest = runs[0]
            body.append(
                f"- **Latest**: {icon(latest['status'])} {local_time(latest['ts'])} — "
                f"{self.run_link(latest)}\n"
            )
        body.append("\n## By platform\n\n")
        for key, group in sorted(by_distro.items()):
            body.append(
                f"- [[{p}{key}-Index|{key.replace('-', ' ')}]] — {len(group)} runs, "
                f"latest {icon(group[0]['status'])}\n"
            )
        for kind in sorted({k for _, k in by_result}):
            body.append(f"\n## By {kind}\n\n")
            for res, group in sorted(by_result.items()):
                if res[1] != kind:
                    continue
                status = group[0]["res_status"].get(res, group[0]["status"])
                body.append(
                    f"- [[{p}{hub_name(*res)}|{res[0]}]] — {len(group)} runs, "
                    f"latest {icon(status)}\n"
                )
        self.emit("README.md", "readme", f"{self.collection} — test runs", body)

    def remove_stale(self):
        """Delete hub notes this script made before but no longer generates."""
        removed = []
        for note in self.base.glob("*.md"):
            if (
                note.name not in self.written
                and frontmatter(note).get("type") == "index"
            ):
                note.unlink()
                removed.append(note.name)
        return sorted(removed)


def main():
    """Parse arguments, read the runs, write the hub notes."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("obsidian_dir")
    parser.add_argument("--collection", required=True)
    parser.add_argument(
        "--prefix", default="", help="vault folder of this collection, e.g. docker/"
    )
    args = parser.parse_args()

    base = Path(args.obsidian_dir)
    if not (base / "runs").is_dir():
        print(f"no runs in {base / 'runs'}; nothing to do")
        return 0

    runs = collect_runs(base / "runs")
    by_distro, by_result = {}, {}
    for run in runs:
        by_distro.setdefault(run["key"], []).append(run)
        for res in run["results"]:
            by_result.setdefault(res, []).append(run)

    hubs = Hubs(base, args.collection, args.prefix)
    hubs.chronological(runs)
    hubs.platforms(by_distro)
    hubs.results(by_result)
    hubs.readme(runs, by_distro, by_result)
    removed = hubs.remove_stale()

    summary = (
        f"{args.collection}: {len(runs)} runs, "
        f"{len(by_distro)} platforms, {len(by_result)} results"
    )
    if removed:
        summary += f"; removed stale: {', '.join(removed)}"
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
