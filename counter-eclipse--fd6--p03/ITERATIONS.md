# Project log

| Stage, date UTC | Owner, purpose and changes | Command and observations | Remaining question |
|---|---|---|---|
| V0, 2026-12-02 · implementation | P03 owner implemented a separate adjacency-gap probe to check whether the matched input pair separates after attenuation. | `python3 probe.py` produced normalized open rates 0.30288/0.30284, dual estimates 0.50859/1.75645, using 50,000 time units per arm. [Saved output](results/probe.json) | Long-run mean separation alone gives no short-exposure accuracy or uncertainty. |
| V1, 2026-12-02 · implementation | P03 owner added two stationary state machines, a timeline tracer, mean inversion, full-time filtered comparator, rejection categories, seed-block bootstrap, physical-mismatch cases and an exact count-variance oracle. | `python3 eclipse.py study --out results` on CPython 3.12.14 completed 5,280 trial rows in 53 cells. `python3 -m unittest -v` passed nine tests including explicit interval and analytic controls. One primary dual rejection and a 1/128 correct-side result under model mismatch are retained. [Report](REPORT.md) | Independent reviewers to inspect methods, reproduce results and probe limits. |
