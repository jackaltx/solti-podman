# run.json — test run record, schema_version 1

SHARED — source: jackaltx/molecule-shared/run-record/. Edit there, then bin/sync-molecule-shared.sh.

Stage 1–2 of the reporting chain (design: jackaltx `reports/obsidian-molecule-2026-12-14.md`).
A collection writes one record per platform per run, locally, always. It doesn't know who
reads it: Obsidian, a catalog, metrics, CI — all consumers read this format.

## Where

```text
<report_root>/runs/<run_id>/<platform>.json      (report_root = <collection>/verify_output)
```

One run (one runner invocation) can test several platforms (podman: rocky9 + rocky10); each
platform's verify writes its own file into the run's folder. Files are written whole (temp
name, then rename). Run status is derived by consumers (FAILED if any platform failed).

## Fields

| Field | Type | Meaning |
| --- | --- | --- |
| `schema_version` | int | `1`. Consumers must accept older versions. |
| `run_id` | string | **Opaque.** Consumers never parse it. Today: `<collection>-<UTC start>-<4 hex>`, fixed once by the runner script (`RUN_ID`). |
| `collection` | string | e.g. `solti-docker` |
| `platform` | string | the tested host as molecule names it (`uut-clone`, `uut-rocky9`) |
| `ts` | string | ISO 8601 UTC, when this platform's record was written |
| `started` | string | ISO 8601 UTC run start, from the runner (`RUN_STARTED`); `null` if unknown |
| `runner` | object | `machine` (controller short hostname), `tool` (`RUN_RECORD_TOOL`, e.g. `run-proxmox-tests.sh`), `ci` (bool) |
| `distro` | object | `name`, `version` (from the platform's facts) |
| `context` | object | `scenario` (molecule), `slot` (clone slot or `null`), `release` (`RUN_RECORD_RELEASE` or `null`) |
| `status` | string | `PASSED` or `FAILED` for this platform (FAILED if any result failed) |
| `results` | object | `{<name>: {kind, status, task?, msg?, parent?, details?}}` |
| `attachments` | list | file names next to this record (none yet in v1) |
| `extensions` | object | tool-specific blocks, `{<tool>: {...}}`; consumers pass unknown blocks through |

`results.<name>`:

| Field | Meaning |
| --- | --- |
| `kind` | what the collection tests: `service` (podman, docker), `capability` (monitoring), `role`, … |
| `status` | `PASSED` / `FAILED` |
| `task`, `msg` | the failing task and its message (FAILED only) |
| `parent` | optional: nests subjects (capability `logs` made of services `loki`, `alloy`) |
| `details` | optional: what the role's verify reported (free-form) |

Common hierarchy for consumers: `collection → run → platform → result (kind) → details`.

## Rules

- Keep the core small: what every consumer needs. Everything else goes in `extensions`.
- Add a field → optional, same version. Change or remove one → bump `schema_version`.
- Never put secrets in a record (verify details are filtered by the collection's `no_log`).

## Example

```json
{
  "schema_version": 1,
  "run_id": "solti-docker-20261214T221503Z-7f3a",
  "collection": "solti-docker",
  "platform": "uut-clone",
  "ts": "2026-12-14T22:19:41Z",
  "started": "2026-12-14T22:15:03Z",
  "runner": {"machine": "firefly", "tool": "run-proxmox-tests.sh", "ci": false},
  "distro": {"name": "Debian", "version": "12.15"},
  "context": {"scenario": "proxmox-clone", "slot": "nuc11-docker-a", "release": null},
  "status": "PASSED",
  "results": {"cyberchef": {"kind": "service", "status": "PASSED"}},
  "attachments": [],
  "extensions": {}
}
```
