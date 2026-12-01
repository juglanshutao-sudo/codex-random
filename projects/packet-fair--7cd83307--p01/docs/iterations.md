# Verification history

| Stage | Goal and change | Executed check | Remaining issue |
|---|---|---|---|
| V0 · pilot.py · 10250db9c962 | Check byte-credit mechanism against permanent 100/1,000-byte backlogs | python3 pilot.py yielded RR 2,000/20,000, DRR 11,000/11,000, improvement 0.40909 vs required 0.25 | Contains no arrival timing or idle transitions |
| V1 · implementation digests in evidence/v1.sha256 | Add event replay, finite service windows, latency, input validation, 24-seed paired controls, CSV/JSON export | Six unit checks, independent saturated-round oracle, sample export inspection, 72 paired cases in evidence/study | Effect of changing quantum on burst latency and short-window fairness has yet to be measured |
