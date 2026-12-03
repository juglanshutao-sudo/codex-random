# P02 V3 independent method check

**通过（单位变换、已知曲线研究和重复测量标准差的条件性结论）。** Reviewer `/root/research_method`, isolated V3 `127b05a27d8055327efba6e7e27d534433c959f5` against V1 `f4a1f43f5ce94849da32c6c52c4a6eb91dd0b35c`. Linux, CPython 3.12.14 and NumPy 2.3.5. I opened the revised PNG. The design subtitle locates the endpoint example, and the dotted marker at .0381 matches the equality of the two primary risk curves.

For each s in {1e200,1e−200,3.25}, I created a CSV with x=y=(−s,0,s), and ran `python edge_slope.py fit INPUT --target 0 --radius 1.5s --sigma s --out OUT` substituting numeric values for radius and sigma. At 1e200 the old fit had returned zero noise gain and zero SD for all methods. V3's linear, quadratic and secant nominal SDs were .7071067811865479, .7071067811865474 and .7071067811865475. Secant gain was 7.071067811865475e−201. Under reciprocal scaling its gain was 7.071067811865475e199 and its nominal SD .7071067811865475. The ordinary 3.25-unit scale agreed also. All nine reported slopes were within 7e−16 of one. Scaled hypot accumulation is used consistently in the gain and its validity checks.

```sh
OPENBLAS_NUM_THREADS=1 python verify.py
python edge_slope.py fit examples/crc-latency.csv --target 1024 --radius 600 --noise-from-replicates --out measured.json
```

On the measured data, (slope, replicate-estimated SD) equals (.2667112,.0346484), (−.0062435,.2997515), (−.0424358,.3066488) for linear, quadratic and secant respectively. The verifier passed both endpoints, 18 scaling and replicate cases, independent site-variance identity, fixed-design crossover, shared-offset counterexample, and 360 direct-refit analytical comparisons. Site-specific noise contributions use squared derivative weights times within-site sample variances, and require independent replicates. Repeated measurements affected by a common offset cannot identify that uncertainty from within-site scatter.

The experiment provides auditable derivative weights and a noise crossover for a fixed one-dimensional LOESS design comparable to NIST's local fits. The CRC example has no independently known curve derivative. Multivariate/robust R LOESS and the generalized-likelihood scope of Fan et al. remain beyond its scope. V1 M1 is closed.
