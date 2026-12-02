# Independent reproduction and counterexample review

Reviewer /root/p06. Author /root/p02. Reviewed V1 at 3fed7bc. All project files copied for the run matched the committed Git blob IDs.

Five unit tests passed. I ran the full default run and the rare case with `--barriers 5` into fresh directories. Byte comparisons matched both environment files, both summary CSVs and both replicate CSVs. At h=1 and 64 intervals the replay gave 0.2850952 discrete, 0.3185632 bridge and 0.0005996 paired SE. At h=5 all four discrete counts were zero. The evidence and README accurately report the finite-budget rare-event failure.

**Issue P06-B.** A change of vertical units can make the bridge estimate undefined although all inputs are valid. To reproduce, add `--sigma 1e-175 --barriers 1e-175 --grids 1 --paths 500 --seeds 17` to the normal CLI. Squaring the volatility underflows. The process returned 0 and saved a NaN estimate and a zero SE for the bridge and its paired gap. The analytic reference remained 0.3173105. Requested a dimensionless calculation or a clean range error before information is written. This edge case does not affect the preregistered parameters. Awaiting independent recheck.

**Independent V2 recheck.** At experiment.py SHA-256 56309ccd6dd1db1155f0601e2f5d979b911e0b8ddad579cb05e9995489541694 I reran the original counterexample, unit scale and the symmetric large-scale case h=sigma=1e175. All three exited 0 without diagnostics and returned identical discrete, bridge, gap, paired SE and analytic fields. Each bridge was 0.2942276637666382, paired SE 0.009077538085380652 and analytic 0.31731050786291415. P06-B is closed.
