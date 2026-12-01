# P04 · Curve Budget · method review

Batch 20261201-e903cee0 · revision ef00d8a · independent reviewer /root/p08 · 2026-12-01 UTC · **changes requested for CSV scoring**.

I checked all project blobs against `git ls-tree -r ef00d8a -- curve-budget--e903cee0--p04`, then ran from a separate copy. Eleven tests passed. The complete grid regenerated 960 raw rows byte for byte. The experiment has matched endpoint-inclusive budgets, identical traces for each selector, original-axis raster bounds and strict metric comparisons with an explicit tolerance. Separate recall, RMSE and binary pixel loss answer distinct questions. Reproduced H2=135/160, H3=57/160. No sampled-population or universal perceptual conclusion follows from the enumerated families.

```sh
python -m unittest discover -s tests -v
python study.py --out /tmp/ax-grid
diff /tmp/ax-grid/raw.csv results/raw.csv
printf 'x,y\n0,-1e30\n1,1\n2,2\n3,1\n' > /tmp/ax-local.csv
python curve_budget.py /tmp/ax-local.csv --budget 3 --method lttb
```

**P04-M1 · major · reproducible.** The last command selects [0,1,3] and returns RMSE 0.0. That polyline reconstructs the four y values as [−1e30,1,1,1]. Its single unit residual gives sqrt(1/4) = 0.5. The finite input and span meet the documented CLI requirements. Global translation by the large negative minimum discards the small local change before scoring. Low-resolution pixel loss can legitimately be zero here.

Required for closure: compute signal residuals in locally stable coordinates, aggregate with an overflow-safe norm, add this CLI regression and rerun the study. If a legitimate score cannot be computed on an input, diagnose it before reporting zero. Review of the provided synthetic grid found no change needed to its original comparisons at their stated precision. Hardware rendering, anti-aliasing and irregular-time datasets were outside the grid.
