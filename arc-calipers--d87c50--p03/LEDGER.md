# Development evidence

| Stage | Work and verification |
| --- | --- |
| V0 — feasibility | Wrote a normalized algebraic fit and profiled-radius solver. Exact circle with known center and radius, straight line, coincident points, translation/scale covariance and an independent finite-difference Jacobian check passed in Python 3.12.14. The registered protocol was written before any fit outcomes. |
| V1 — experiment | Ran experiment.py on all 1,440 independent clouds, both frames and both methods. Saved 5,760 rows, 2,880 translation pairs, 60 summary cells, three decisions and the plotted origin comparison. Exported a replayable worst-case point cloud. Inspected the generated plot and replayed the fixture via the normal CLI. |
| V2 — independent review | Awaiting the batch review and subsequent retest. |
| V3 — deepening | Pending review. A scientifically relevant next check concerns the near-line degeneracy and the uncertainty of the observed quantile reversal. |
