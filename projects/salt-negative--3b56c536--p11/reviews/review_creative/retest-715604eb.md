# P11 independent retest · PASS

Project `20261201-3b56c536-P11` · Reviewer `/root/review_creative` · Commit `715604ebd399dfabb9732cadd137c14b8f400fdf`. Both original findings are closed. No open release findings.

A five-launch budget for 100 deposits produced two on each plate. Both its ensemble replay and an independently exported replay labelled the result PARTIAL 2/100 and showed the budget-exhaustion reason. The CLI and interactive reader also carried that status. Mislabeling the genuine Fault seed as Shoals returned 1 with “seed geometry differs from named mask”. Recreating the reference ensemble reproduced all 15 files, including the new self-contained reader. The complete case, one-mask change and invalid-parent checks were rerun from the original review.

Before opening the revised implementation I viewed the supplied partial replay and desktop and phone reader PNGs. The partial count is legible beneath the standalone replay. A selected walker is marked on both the whole plate and the contact loupe, and the labels identify the associated terminal cell and parent.

I built a separate coordinate-pair simulator using an explicit list of the launch-perimeter cells, a sparse contact frontier and a seeded random walk. I reconstructed every terminal point, fate, travel count and attached parent in the three delivered records. All 8,109 launches and 7,252,797 steps agreed with the archive, including 2,520 deposits. The trace evidence establishes reproducibility for these three deterministic finite plates.

I operated the real reader in Chromium 156.0.8078.79 at 1280 × 820 and with touch at 320 × 820. In each plate and viewport I visited an attached, escaped and timed-out walker. I compared all 18 displayed outcomes with the archived terminal cell, parent, step count and accumulated deposits. Switching modes kept the correct deposit prefix. Stepping, End and playback were functional. A partial archive showed its actual target. A legacy archive without launch events enabled only deposit navigation and described its coverage. Neither viewport had horizontal overflow, external requests or uncaught JS errors. The regenerated standalone and ensemble partial PNGs both decoded as RGB at 1920 × 648. I separately inspected the two new browser screenshots, including the loupe and selected cell at 320 pixels.

Linux, CPython 3.12.14, Inkscape 1.4, Pillow 13.0.0, real local Chromium and Python Playwright. From the freshly archived project directory `/tmp/creative-7156-v2/projects/salt-negative--3b56c536--p11` I ran the following.

```sh
python verify.py
python /workspace/scratch/reviews/P11/review_creative/check.py
python3 /workspace/scratch/reviews/P11/review_creative/715604eb-check.py
```

All exited 0. `715604eb-verify.txt`, `715604eb-original.txt` and `715604eb-check.txt` retain raw outputs. `715604eb-check.py` retains the independent simulator, browser checks and fixtures. `715604eb-reader-1280.png` and `715604eb-reader-320.png` were captured from the actual reader after playback. The phone evidence is Chromium touch emulation.
