# Sprigtrace V4 independent release retest

Project 20261201-3b56c536-P13 · Reviewer /root/review_studio · Immutable commit 644c0e956ffce09cfe26723092eb92c74e8b8b8e · **PASS. The standalone mobile SVG readout issue is closed.**

I opened the supplied phone images before reading the changes, then inspected my own screenshots after tapping the shipped Fen Plume SVG in Chromium 156.0.8078.79. Each Playwright context used real Chromium mobile-layout mode, touch enabled, a device scale factor of 2 and a fresh standalone SVG document served over loopback. No external browser requests occurred. Measurements use displayed CSS pixels with the visual viewport scale applied.

| Phone viewport | Visible artwork width | Visible font size | Readout width | Tap readout | Stroke |
| --- | ---: | ---: | ---: | --- | ---: |
| 320 × 640 | 320 px | 16 px | 192.66 px | 372.500, 365.000 | 128 |
| 390 × 844 | 390 px | 19.5 px | 234.81 px | 371.282, 367.179 | 128 |

Both viewports reported visual scale 1. The readout stayed within the sheet and below the statistics. At 390 px the previous commit rendered a 318 px sheet and an approximately 5.6 px readout. The new screenshots show the full-width sheet and readable coordinates. In both touch trials the exact readout passed back to the CLI selected the intended stroke and reproduced the entire numbered query, including ancestry 2:7 → 6:20 → 7:12 → 7:12 → 7:12. This test covers Chromium mobile emulation.

Compared with a clean archive of 34ba124d, all serialized polyline attributes and the viewBox matched for all 240 Fen Plume strokes, all three Fork strokes and all 642 Wind Comb strokes. The offline standard-library verifier completed with exit 0, including 105 independent grammar cases, 30 SVG-oracle queries and 47 publication/error checks.

## Reproduction

```sh
mkdir -p /tmp/reviewstudio-644c0e95
git -C /workspace/20261201-3b56c536 archive 644c0e956ffce09cfe26723092eb92c74e8b8b8e | tar -xf - -C /tmp/reviewstudio-644c0e95
mkdir -p /tmp/reviewstudio-34ba124d
git -C /workspace/20261201-3b56c536 archive 34ba124d859c02a9eb3234d6fb969338d4480b51 | tar -xf - -C /tmp/reviewstudio-34ba124d
cd /tmp/reviewstudio-644c0e95/projects/sprigtrace--3b56c536--p13
python -B verify.py
python -B /workspace/scratch/reviews/P13/review_studio/retest-644c0e95.py
```

Exact raw measurements, geometry hashes and query lineages are in retest-644c0e95.txt. Verifier output is in retest-644c0e95-verifier.txt. The two fresh screenshots are retest-644c0e95-320.png and retest-644c0e95-390.png.
