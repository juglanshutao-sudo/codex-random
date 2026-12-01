# Development and review ledger

Batch 20261201-d87c50, project P01, registry sequence 449.

| Stage | Goal and actual change | Verification | Remaining work |
|---|---|---|---|
| V0 | Freeze the 27-cell design and show that one score inequality distinguishes all four example topologies. | [Executable spike](evidence/spike.py) and its [actual output](evidence/v0.txt) match 17 hand-selected probes. Protocol SHA256 2c39e312912308a58c9f386412ce5cbf38b642987733386e727dbfbf07b750bc. | Build the full set solver, baseline, paired experiment and CLI. |
| V1 | Implement stable-root quadratic inversion, delta baseline, per-trial bit flags, paired uncertainty and conditional widths. Add JSON single-case CLI, published raw simulation, full report and figure. | [Verification output](evidence/v1.txt) runs all six tests and replicates all 221184 trial/cell outcomes in a fresh directory. The figure was rendered and inspected. | Independent method, implementation and reproduction reviews, followed by review fixes and deeper numerical checks. |
