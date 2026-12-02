# P05 independent operations review — V1

- Reviewer: `/root/review_ops`; no implementation participation.
- Reviewed commit: `232a981f5040e809bd32fcb35ebc4169e627021e`
- Project tree: `459bbc0fc8f80463194900202974cf99b83341bd`
- Canonical source SHA-256: `7773b45d5e9d48c612d325ddca31a8770c91a770645ff68e606f5a4a686410ce` (12 files; workspace bytes checked against immutable commit).
- Verdict: **pass**. No Important/Critical finding in the exercised contract. This is V1 review, not approval of later V3 or repository publication.

## Actual examination

Read the complete `counter.py`, `journal.py`, `desk.py`, both test modules, README, design and fixed P05 brief. The journal holds `BEGIN IMMEDIATE` across replay, validation and append; all source claims were checked against actual process output.

Ran the documented demo and five declared tests successfully. Separately wrote and executed `ops-v1-evidence/review_probe.py`: **37 actual CLI processes**, including two launched concurrently. The custom scenario registers two items with different cleaning durations, reserves a kit and a competing member, checks out the kit, returns a damaged member while retaining custody of the other, promotes the satisfiable single-item request, repairs the damaged item without stealing that reservation, returns the single item, waits for actual cleaning completion, and then checks out the original kit request inside its remaining pickup window.

The 10:24 pickup refusal leaves both operation history and the last committed 10:20 logical clock unchanged. A duplicate partial return, a nonexistent kit member, and a backwards clock are rejected. Two independent processes compete for the same 11:00–12:00 member/kit interval: exit codes **0 and 2**, one reservation committed. An exported backup is reopened in a fresh SQLite database; complete report and audit equal the original. Export refuses an existing path without changing bytes. A backup with forged derived events is rejected with zero restored records. Full commands, stdout/stderr, final report, actual backup and SHA-256 are retained.

## Findings and limits

No fix is required by this V1 review. The declared local trust boundary is accurate: the journal is replay-verifiable but a same-user file editor can replace both commands and derived events; no authentication/tamper-resistance is claimed. Query snapshots deliberately use the last successful logical time, and the help explains `tick`. This reviewer did not test power-loss durability or claim distributed use.

No large-history performance benchmark is provided. Every operation replays the history and reconciles bookings, so latency and practical history size remain an explicit benchmark gap. A useful V3 could add a trustworthy earliest whole-kit availability explanation that distinguishes predictable cleaning from unknown overdue custody; this is a suggestion, not an invented current defect.

## Evidence

- [Source binding](ops-v1-evidence/source-binding.json)
- [Independent probe](ops-v1-evidence/review_probe.py) and [raw commands](ops-v1-evidence/commands.json)
- [Probe result](ops-v1-evidence/probe-result.json)
- [Declared demo and tests](ops-v1-evidence/declared-commands.json)
- [Verified backup](ops-v1-evidence/verified-backup.json)

The original author remains the correction owner if later work introduces a regression; independent recheck will bind that new source version.

## Accessible remote binding

Read-only Git object comparison independently confirms remote commit `3d52f04c32a92bd41324b67fe8599c7467603468` has the identical complete project tree `459bbc0fc8f80463194900202974cf99b83341bd` as the reviewed local snapshot.
