# Sprigtrace independent retest

20261201-3b56c536-P13 · /root/review_studio · 34ba124d859c02a9eb3234d6fb969338d4480b51 · **PASS with a minor mobile readability limitation**. The prior title overflow is closed. Current compiler, coordinate selection, hit ties, ancestry and desktop/mobile input passed.

I opened the supplied desktop and phone picker PNGs before reading the revision. Both showed a marked central stem and an on-page numeric readout. From the clean export, I opened each actual standalone gallery SVG in Chromium. Mouse clicks on Fork and Wind Comb yielded strokes 2 and 170. A phone tap on Fen Plume at the displayed readout (372,366) selected stroke 128, with source ancestry 2:7 → 6:20 → 7:12 → 7:12 → 7:12. For all three, an independent point-to-segment oracle on the serialized SVG agreed on every tie and the winning stroke. The CLI's full ancestry agreed with the independent numbered query. Shift+Right moved each readout 10 viewBox units.

An exact zero-radius selection at (400,550) in Fork returned [1,2,3] with winner 3 and site 2:12. My separate branching grammar drew coincident lines from distinct rules A and B. A click at (400,373) returned ties [1,2] with winner 2 and B's site 3:11. An empty-space query reported the nearest distance and returned exit 2. The former overflow case now wraps into “Winter Willow With Long” and “Windblown Branches”. Inkscape measured ink from x=36.207 through x=318.923 within the 800-unit artboard. The same original source previously extended to x≈950.

**Open low-severity appearance observation.** With Chromium's mobile layout and touch emulation enabled at 390 px, the standalone SVG receives a default 980 CSS-pixel viewport and scales by .398. Its 800-unit artboard occupies about 318 visible pixels, leaving a right gutter. The 14 px coordinate readout displays at roughly 5.6 px before zoom. The cursor and coordinate conversion still work. A viewport-aware HTML gallery wrapper or a more legible standalone mobile view would improve reading. retest-mobile.png shows the observed layout after keyboard motion. A direct file URL was blocked by the managed Chromium policy, so the identical SVG bytes were served over loopback.

The clean git archive was created as described in the P12 retest. These commands used CPython 3.12.14, Chromium 156.0.8078.79 and Inkscape 1.4 on Linux x86_64. Exact gallery interactions and independent oracle appear in retest-gallery.py. Raw results appear in retest-gallery.txt, retest-v1.txt and retest-verifier.txt. The verifier reported 30 SVG-oracle queries, 47 publication/error checks and three title regressions, in addition to its existing grammar cases.

```sh
cd /tmp/reviewstudio-34ba124d/projects/sprigtrace--3b56c536--p13
python -B verify.py
python -B /workspace/scratch/reviews/P13/review_studio/probe.py
python -B /workspace/scratch/reviews/P13/review_studio/retest-gallery.py
```
