# Experimental record

| Stage | Goal and change | Verification | Remaining question |
| --- | --- | --- | --- |
| V0 | Check a reference independent of production code. A short scalar AGM calculation, SciPy K evaluation and adaptive DOP853 descending-event check covered all four angles. | Maximum AGM/ellipk period difference 4.80×10⁻¹³ and event/quarter-period discrepancy 6.99×10⁻¹³. [Probe](v0_probe.py) · [Output](../evidence/v0.txt) | A single event cannot establish long-time force-budget behavior. |
| V1 | Implement three counted integrators, Hermite crossing extraction, windowed drift, per-group event matching and a complete reproducible 48-run experiment with a four-panel figure. | Seven tests, including an independently integrated RK4 trajectory and a real CLI export. The sweep in a second output directory reproduced the CSV and JSON bytes. Six energy/timing rank reversals among 15 eligible groups. [Raw outputs](../evidence/sweep/) · [Example trajectory](../evidence/example/trajectory.csv) | Awaiting independent method, prior-work and reproduction review. Equal-energy release from a different point on the orbit is the preregistered extension. |
