#!/usr/bin/env python3
# SHARED — source: jackaltx/molecule-shared/obsidian/. Edit there, then bin/sync-molecule-shared.sh.
"""Regenerate a collection's Obsidian hub notes from its write-once run records.

Reads   <dir>/runs/*/run-*.md frontmatter (+ <svc>-service.md status when present)
Writes  <dir>/README.md, index.md, <Distro>-<major>-Index.md, <Svc>-Service.md
Removes hub notes (frontmatter type: index) in <dir> that are no longer generated.
Never touches runs/. Atomic writes (temp + rename) for NFS.

Usage: regenerate-indices.py <obsidian_dir> --collection solti-docker [--prefix docker/]
"""
import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import yaml


def frontmatter(path):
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
    """'Debian 12.15' -> 'Debian-12'; 'Rocky Linux 9.6' -> 'Rocky-Linux-9'."""
    parts = str(distribution).split()
    if len(parts) < 2:
        return str(distribution).replace(" ", "-") or "Unknown"
    return "-".join(parts[:-1] + [parts[-1].split(".")[0]])


def as_list(value):
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    if value:
        return [s.strip() for s in str(value).strip("[]").split(",") if s.strip()]
    return []


def local_time(ts):
    try:
        return datetime.fromisoformat(str(ts).replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return str(ts)


def icon(status):
    return "✅" if status == "PASSED" else "❌"


def write(path, content):
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("obsidian_dir")
    ap.add_argument("--collection", required=True)
    ap.add_argument("--prefix", default="", help="vault folder of this collection, e.g. docker/")
    args = ap.parse_args()

    base = Path(args.obsidian_dir)
    runs_dir = base / "runs"
    if not runs_dir.is_dir():
        print(f"no runs in {runs_dir}; nothing to do")
        return 0
    p = args.prefix
    now = datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z")

    runs = []
    for run_dir in sorted(runs_dir.iterdir()):
        summaries = sorted(run_dir.glob("run-*.md")) if run_dir.is_dir() else []
        if not summaries:
            continue
        fm = frontmatter(summaries[0])
        if not fm.get("timestamp"):
            continue
        services = as_list(fm.get("services_tested"))
        status = str(fm.get("overall_status", "UNKNOWN"))
        svc_status = {}
        for s in services:
            sfm = frontmatter(run_dir / f"{s}-service.md")
            svc_status[s] = str(sfm.get("status", status))
        runs.append({
            "dir": run_dir.name,
            "note": summaries[0].stem,
            "ts": str(fm["timestamp"]),
            "dist": str(fm.get("distribution", "Unknown")),
            "key": distro_key(fm.get("distribution", "Unknown")),
            "status": status,
            "services": services,
            "svc_status": svc_status,
        })
    runs.sort(key=lambda r: r["ts"], reverse=True)

    def run_link(r, label=None):
        return f"[[{p}runs/{r['dir']}/{r['note']}|{label or r['dist']}]]"

    hub = f"[[{p}README|← {args.collection}]] | [[{p}index|All runs]]"
    head = "---\ntype: index\ncollection: {c}\nindex_type: {t}\nlast_updated: {n}\n---\n\n"
    written = set()

    # index.md — every run, newest first
    lines = [head.format(c=args.collection, t="chronological", n=now),
             f"# {args.collection} — all test runs\n\n", hub, "\n\n"]
    for r in runs:
        lines.append(f"- {icon(r['status'])} {local_time(r['ts'])} — {run_link(r)} — "
                     f"{', '.join(r['services'])} — {r['status']}\n")
    write(base / "index.md", "".join(lines))
    written.add("index.md")

    # <Distro>-<major>-Index.md
    by_distro = {}
    for r in runs:
        by_distro.setdefault(r["key"], []).append(r)
    for key, rs in sorted(by_distro.items()):
        lines = [head.format(c=args.collection, t="platform", n=now),
                 f"# {args.collection} — {key.replace('-', ' ')}\n\n", hub, "\n\n"]
        for r in rs:
            lines.append(f"- {icon(r['status'])} {local_time(r['ts'])} — {run_link(r, r['dist'])} — "
                         f"{', '.join(r['services'])} — {r['status']}\n")
        write(base / f"{key}-Index.md", "".join(lines))
        written.add(f"{key}-Index.md")

    # <Svc>-Service.md (capitalized, as the run notes link it)
    by_svc = {}
    for r in runs:
        for s in r["services"]:
            by_svc.setdefault(s, []).append(r)
    for s, rs in sorted(by_svc.items()):
        name = f"{s.capitalize()}-Service.md"
        lines = [head.format(c=args.collection, t="service", n=now),
                 f"# {args.collection} — {s}\n\n", hub, "\n"]
        groups = {}
        for r in rs:
            groups.setdefault(r["key"], []).append(r)
        for key, grs in sorted(groups.items()):
            lines.append(f"\n## {key.replace('-', ' ')}\n\n")
            for r in grs:
                st = r["svc_status"].get(s, r["status"])
                lines.append(f"- {icon(st)} {local_time(r['ts'])} — "
                             f"[[{p}runs/{r['dir']}/{s}-service|{r['dist']}]] — {st}\n")
        write(base / name, "".join(lines))
        written.add(name)

    # README.md — map of content
    last = runs[0] if runs else None
    lines = [head.format(c=args.collection, t="readme", n=now),
             f"# {args.collection} — test runs\n\n",
             "Generated from the write-once records in `runs/`; regenerated after every molecule run.\n\n",
             f"- **Runs**: {len(runs)} — [[{p}index|all, newest first]]\n"]
    if last:
        lines.append(f"- **Latest**: {icon(last['status'])} {local_time(last['ts'])} — {run_link(last)}\n")
    lines.append("\n## By platform\n\n")
    for key, rs in sorted(by_distro.items()):
        lines.append(f"- [[{p}{key}-Index|{key.replace('-', ' ')}]] — {len(rs)} runs, latest {icon(rs[0]['status'])}\n")
    lines.append("\n## By service\n\n")
    for s, rs in sorted(by_svc.items()):
        st = rs[0]["svc_status"].get(s, rs[0]["status"])
        lines.append(f"- [[{p}{s.capitalize()}-Service|{s}]] — {len(rs)} runs, latest {icon(st)}\n")
    write(base / "README.md", "".join(lines))
    written.add("README.md")

    # Drop hub notes this script made before but no longer generates (e.g. old version-named indices)
    removed = []
    for f in base.glob("*.md"):
        if f.name not in written and frontmatter(f).get("type") == "index":
            f.unlink()
            removed.append(f.name)

    print(f"{args.collection}: {len(runs)} runs, {len(by_distro)} platforms, {len(by_svc)} services"
          + (f"; removed stale: {', '.join(sorted(removed))}" if removed else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
