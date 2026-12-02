# Development record

## V0 · Reproduce the most consequential assumption

Target: establish the kg-to-mg conversion and recover the teaching notebook's discharge from the original dated readings and the independently fitted concentration slope. Before comparing the alternative background and quadrature rules, use the archived notebook's first 150 readings, its strict 190 < t < 700 s mask, right rectangles and 100 kg. A one-decimal result differing from 11.9 m³/s refutes this replay. The CSV footer and the executable notebook agree on mass. See SOURCES.md for the contradictory annotations.

Run `python3 probe.py`. The saved standard output in `evidence/v0.json` records sample count, slope, intercept, R², background, area and discharge. The notebook's own answer is an arithmetic check within the same dataset. A field validation requires an independent measurement. Next stage: auditable two-window integration with timestamp and completeness checks.
