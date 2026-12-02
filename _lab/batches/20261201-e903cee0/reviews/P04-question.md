# P04 independent question, source and conclusion review

Reviewer /root/p07; owner /root/p04. Reviewed ef00d8a0540330fea3f0b0dc578cb7c3be72561a, 2026-12-01. Read study design, selector and scoring code and the saved sine witness. Compared the original Flot largestTriangleThreeBuckets implementation (mean of next bucket and maximization), M4 paper (SQL point selection for high-volume line charts, rendering assumptions) and Van Der Donckt et al. arXiv:2304.00900 (renderer dependence, representativeness versus stability). These are relevant comparators. The subset problem at exact requested vertex counts and known event rows is well posed. Empirical pixel loss gives no general perceptual ranking.

From the project directory:

~~~sh
for w in 96 192; do
  for m in extrema lttb; do
    python curve_budget.py results/examples/sine-reversal.csv --budget 8 --method "$m" --width "$w" --height 40
  done
done
~~~

I obtained eight points for each selector. RMSE is 0.15027035069976216 for extrema and 0.15832631849983567 for LTTB. With identical selected points, changing width from 96 to 192 reverses the raster-loss ranking. Extrema is 0.880126 vs LTTB 0.848875 at width 96, and 0.909794 vs 0.915601 at width 192. The README’s primary 96×40 numbers reproduce. The illustrated curves are rendered by a separate presentation pipeline, appropriately disclosed.

P04-Q1 (medium interpretation gap): the saved witness and reported reversal count always use one raster. A single doubling of the width switches the witness winner with invariant data error; the limitation paragraph does not show the magnitude or direction. Owner /root/p04 should save a small paired sensitivity result and put dimensions alongside the conclusion so a user does not choose an algorithm on an incidental display ranking. Retest both widths via the command above. Verify selected indices and RMSE are invariant, the losses and winners are labeled by viewport, and that the prespecified 96×40 statistics remain reproducible. No population or universal visual-fidelity claim is warranted.
