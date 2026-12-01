# Research record

## V0 · branch and measurement feasibility

Frozen protocol in PROTOCOL.md. A circular-angle probe at ±0.1° across the seam produced signed corrections of −0.8 and +0.8 minutes where subtraction without wrapping gave +1439.2 and −1439.2 minutes. Run `python3 v0_probe.py` to reproduce `evidence/v0.txt`. Retrieved JPL monthly hour angles and DUT1 from a Dec 2026 service snapshot. It uses observed Earth orientation for the 2024–25 sample.

## V1 · paired daily experiment

The CLI solves Kepler's equation by Newton iteration and exports two model predictions plus their signed difference for each date. The default 14,610-row run rejects H1 and supports H2 on its 13 prespecified dates. Six tests exercise analytic identities, ephemeris unit conversion, leap day, solar seasons and branch behavior. Preserve primary evidence across further analysis.
