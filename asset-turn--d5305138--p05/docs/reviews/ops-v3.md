# P05 independent final operations review — V3

**Verdict: pass.** No Critical, Important or Minor defect found within the documented local-counter scope. The new whole-kit planner and versioned plan adoption are substantive working additions, and the original custody workflow still passes fresh regression checks.

## Reviewer and immutable source

Reviewer: `/root/review_ops`, ordinary independent operations reviewer, with **no implementation participation**. Review source is local commit `41def9adb283d26b043b7d760696a442818f4b72`, complete project tree `6930bd98d85cc1b350fcccaa7d01313c5f74f3aa`. The batch canonical helper binds **21 files** to SHA-256 `10d67315a6aa859f0bc93898445a48e59f92257f2b40a9c0e77cea98f957ed5b`. I compared each bound working file against the committed bytes. The same helper on accessible remote commit `f88c79a2829a37fa7ecd6c0008331bec298ccfd2` returns the identical canonical hash, file list, and complete project tree. This is a named immutable-commit comparison, not a claim about a moving branch.

Read the actual project brief, common contract, review contract, relevant root specification, complete current domain model, planner, journal, CLI, README and plan protocol, and previous independent findings. V1 had no required correction. This final review contains fresh execution; it does not substitute the author's reports for execution.

## Independent availability oracle

`ops-v3-evidence/review.py` generates **576 calendar queries** from 72 fixed-seed three-member calendars, independently accepts calendar entries by occupied-minute intersection, then checks every candidate start minute. The oracle builds physical minute cells for use plus per-item cleaning; it does not use the production interval-union or conflict implementation. It covers one-item and whole-kit requests, 0–7 minute cleaning times, multiple bookings per member, durations 1/4/9/17, distinct search windows, gaps and exact boundaries. Every returned start range expands to exactly the expected start set, and every earliest result equals the first independently valid start.

A further **84 queries over seven reachable custody states** cover expected return, partial actual return and cleaning, damaged-item repair, waiting requests, repair-triggered promotion, overdue custody and final return. They independently compare minute sets for each member and the complete kit. The new CLI also directly returns `unknown` with no earliest start for a kit with an unrepaired member.

The interval algorithm is sound for the declared model: for an existing use `[b,e)` and cleaning `c`, a new use of length `D` at integer `s` conflicts precisely when `[s,s+D+c)` intersects `[b,e+c)`. Its forbidden integer starts are `[b-D-c+1,e+c-1]`, clipped to `[L,H-D]`. The complement of the union across fixed members is exactly their simultaneous availability. Actual cleaning constrains start time, an already-returned member no longer inherits the old loan's occupancy, and unknown repair/overdue end times suppress recommendations. The implementation's formulas match this derivation; random and engineered tests supply additional checks, not a replacement proof.

## Complete real CLI and persistence

**50 independently orchestrated CLI processes** ran from a separate evidence directory containing only `counter.py`, `desk.py`, `journal.py` and `planner.py`. This checks the documented standard-library-only distribution without relying on project cwd, a package install, or another project.

The actual workflow creates assets and kit, records staggered reservations, queries the complete start ranges, saves a named plan, reopens it in a new process, adds an unrelated asset and successfully adopts the still-valid saved time. In the concrete example, 10 minutes of whole-kit use first fits at **08:25–08:35**; complete possible starts are **08:25–08:28** and **08:52–09:00**. A conflicting adoption at later logical time is rejected with both conflicting member IDs; audit and counter time remain unchanged.

The workflow edits target and duration using the correct revision, rejects stale revisions and nonpositive durations, and then launches **two real overlapping processes** for a revision update and **two real overlapping processes** for adoption. Each race has exactly one success and one exit-2 conflict. The surviving revision is 3 and exactly one winner booking exists. This is an actual process race, not a mocked concurrent call.

Export writes a complete backup, refuses to overwrite it, and preserves its bytes on refusal. A fresh SQLite database restores the backup; audit, current holdings and bookings, and the revision-3 plan equal the pre-export values. A deliberately altered saved-plan event is rejected on replay and leaves the destination journal empty. A five-command old-format backup containing no plan operations also restores through the current CLI. Unknown plans cannot be adopted; invalid read-time flags and fractional-minute timestamps return exit 2. All subprocess commands, UTC start/end timestamps, exit codes, stdout and stderr are retained in `commands.json`.

## Original workflow regression and inspection

The actual current test command ran **10 tests**, all passing, including the original five custody/transaction checks. I also ran both `examples/demo.py` and `examples/planning.py` afresh and inspected their JSON receipts and recovered final state. The original demonstration executes checkout, partial damaged return, repair, queue changes, cleaning, cancellation and restoration; it finishes with both kit members available and an equal restored history. The new demonstration finishes with an actual-cleaning boundary of 10:55 and an exact ten-minute feasible use ending at 11:05. CLI JSON receipts are the intended interface; no GUI or browser result is claimed.

## Findings and limits

No open findings; no original V1 finding required closure. Failed commands are atomic with respect to journal/state and logical time because replay, reconciliation, revalidation and append occur under the same `BEGIN IMMEDIATE` transaction. A plan remains a persisted snapshot, not a hold: adoption tries its saved earliest slot and fails if that slot or revision is no longer valid. This is consistent with the README and was observed directly.

This review does not establish multi-site coordination, user authorization, tamper-proof audit, crash/power-loss recovery, or large-history throughput. The local trusted-counter limits remain explicit. New availability forecasts rely on expected due times only while custody is not overdue; the saved assumption list is therefore operationally meaningful.

## Fresh evidence

- `ops-v3-evidence/source-binding.json` and `remote-source-binding.json`: exact canonical bindings.
- `ops-v3-evidence/review.py`: independent oracle and real CLI workflow.
- `ops-v3-evidence/minute-oracle.json`: all 660 independently checked queries and outcomes.
- `ops-v3-evidence/commands.json`: 53 top-level commands, including 50 CLI invocations, one test run and two demonstrations, with actual timestamps, exit codes and output.
- `ops-v3-evidence/backup.json`, SQLite databases, and tampered/legacy backups: concrete persistence evidence.
- `ops-v3-evidence/run.log`, `summary.json`, `environment.json`: raw final outcome and runtime context.
