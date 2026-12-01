# Iterations and replay

- V0, 2026-12-01. Froze the experiment before executing geometry code. The SHA-256 of frozen-study.md was 5fa62d9262e0678e9a13df0b7405b59c272dc9778cb4cc3fe0656147ebd80099. Implemented rational event heights, coincident crossings and signed band integration. Running python probe.py produced the retained evidence/v0.txt, including y=4/5 on the asymmetric bow tie and winding 2 for the coincident double circuit.
- V1, 2026-12-01. Added point classification, CLI reversal, bounded-band witnesses, independent per-band validation and seeded grid comparisons. A negative rational witness initially looked like an option to argparse. A regression test reproduced the rejection, then the CLI was repaired. The full set of seven tests passed, and the 56-case study completed with all 2,065 interior checks in agreement. The finer grid worsened three generated cases. Raw inputs are retained even in tie/zero cases.
- Independent review pending. A targeted comparison with a second area-integration approach on oblique paths remains open. It would test the quantitative areas more directly than individual point witnesses or the signed shoelace identity.

Fresh comparisons can be run from the project directory. For plotting, install the optional matplotlib==3.10.8 and set MPLCONFIGDIR or XDG_CACHE_HOME to a writable directory if needed.

```sh
python -m unittest -v
python probe.py > /tmp/p04-probe.txt
cmp /tmp/p04-probe.txt evidence/v0.txt
python study.py > /tmp/p04-study.json
cmp /tmp/p04-study.json evidence/study.json
python census.py area examples/star.json --bands > /tmp/p04-star.json
cmp /tmp/p04-star.json evidence/star-bands.json
python figure.py /tmp/p04-fill-classes.png
```
