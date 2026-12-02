# P04 · Curve Budget · final method retest

Batch 20261201-e903cee0 · independent reviewer /root/p08 · 2026-12-02 UTC · **pass at dae8d292**. P04-M1 and its subsequent cancellation case are closed for the stated signal-scoring contract.

At 8934c9b the original large-outlier case correctly returned 0.5 and the full grids reproduced, but a second example (middle value 1 between opposite ±1e30 endpoints) returned zero in the public CLI. I sent the reproducer to the owner. I extracted every file from dae8d292 directly with `git show dae8d292:<path>` into a fresh temporary directory and reviewed the new fallback. For near-cancelling weighted terms it computes the interpolation residual using rational arithmetic on the actual binary64 input values. The aggregate norm scales residuals before squaring.

```sh
python -m unittest discover -s tests -v
printf 'x,y\n0,-1e30\n1,1\n2,2\n3,1\n' > /tmp/ax-original.csv
python curve_budget.py /tmp/ax-original.csv --budget 3 --method lttb
printf 'x,y\n0,-1e30\n1,1\n2,1e30\n' > /tmp/ax-mid.csv
python curve_budget.py /tmp/ax-mid.csv --budget 2
python study.py --out /tmp/ax-v4-study
python cameras.py --out /tmp/ax-v4-cameras
```

Fourteen tests passed. The original command selected [0,1,3] and measured 0.5. The second command selected [0,2] and measured 0.5773502691896257, agreeing with 1/√3. As an additional norm check, a five-point trace [0,1e300,0,−1e300,0] scored with its endpoints gave 6.324555320336759e299, agreeing with 1e300 × √(2/5).

All regenerated study and camera files were byte-identical to the corresponding checked-in files. The 960 observational rows reproduce H2=135/160 and H3=57/160. I grouped all 640 camera rows by (frequency, phase, budget), checked invariant RMSE per selector across four cameras for each of the 160 cases, and recomputed strict reversals directly from the two loss columns with the 1e−12 tie tolerance. Counts were 41 (48×40), 0 (96×40), 30 (192×40) and 29 (192×80). The camera follow-up measures the two selectors on synthetic sine signals using the stated binary raster. The report appropriately confines its claims to those measurements.
