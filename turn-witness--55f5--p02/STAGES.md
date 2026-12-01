# Development and checks

| Stage and kind | Goal and actual change | Owner check and observed result | Remaining gap |
| --- | --- | --- | --- |
| V0 · material | Constructed two integer vectors for which unit determinant is lost by binary64 multiplication. | /root/p02 ran `python3 evidence/v0_probe.py` on CPython 3.12.14. The products differ by 1 and their rounded difference is 0. [Output](evidence/v0.json) | Need a general finite-input predicate. |
| V1 · material | Added the guarded 2D predicate, exact integer implementation, separate rational oracle, CLI and experiment. Fixed primary criteria before measurement. | /root/p02 ran six unit tests, CLI replay and the 3584-triple preregistered benchmark. Zero robust/always-exact mismatches on this corpus, both preregistered criteria met. [Primary raw data](evidence/v1-primary.json) | Independent review pending. Conservative range check spends exact work on extreme but well-conditioned triangles. [Secondary plan](evidence/scaling-plan.md) |
