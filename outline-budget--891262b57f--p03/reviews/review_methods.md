# R2 methods review — P03 · Outline Budget

Target: P03, outline-budget--891262b57f--p03. Commit: c9db846528c2d8929898a8c1620f673dc10e12c3. Independent reviewer: /root/review_methods. Implementation participation: none. Environment: Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, GCC C++ 14.2.0. Exact Git tree blobs were extracted and run in scratch.

**Secondary reproducibility issue open; primary registered inference passes.** A stand-alone compare of a registered family/variant uses a different surface sampling seed from bench. In silhouette.py/main, SEED+i uses the position within the current command, hence i=0 in compare. Run `OPENBLAS_NUM_THREADS=1 python -B silhouette.py compare --family braid --variant 1 --out <single>` and compare its silhouette/192 row to the registered braid-1 row. Both measured 5.60046567451747 px on held-out outlines. The single run produced surface 0.009636614485130802, seed 20261201; bench produced 0.009593554787831207, seed 20261202. Compare offers no option to request the registered seed. Correction: derive the registered seed from (family,variant) in both modes or expose the seed explicitly and document replay. This affects individual surface measurements. The default full bench reproduces the primary decision.

**Full and independent verification.** `OPENBLAS_NUM_THREADS=1 python -B silhouette.py bench --out <new-dir>` reproduced views.csv, meshes.csv, result.json and protocol.json byte-for-byte. All 112 individual geometry.zip members matched the distributed member contents, while ZIP container timestamps differed. Registered meshes all hit their target of 108 or 116 triangles. The four methods share the endpoint QEM and fraction, the three locked methods use the same lock count, and free has zero locks. This compares final geometric cost at a matched face count. Additional contour rendering work is outside that budget. Ten unit tests passed using `OPENBLAS_NUM_THREADS=1 python -B -m unittest -q`.

The independent probe rebuilt the primary data reduction from all 3,840 view rows, selecting only variants 0 for baseline calibration and variants 1–3 for estimation. It selected free and measured gain 0.0019892520261919344. I exhaustively enumerated all 27^4 = 531,441 equiprobable ordered bootstrap resamples (three complete paired meshes per family), obtaining an exact bootstrap percentile interval [−0.03517941,+0.04727556]. The 5,000-draw registered interval [−0.03529821,+0.04673769] yields the same decision against +0.10. Every method reached the same face count on each mesh and every identity-mask score was zero. I read the bundled OBJ geometry for the occluded knot braid-1, independently rasterized source and reduced triangles using three oriented half-plane signs per subpixel, thresholded 2/4 coverage and queried two independent KD trees of boundary-pixel coordinates. For held-out camera index 13, the symmetric 95th percentile was 6.324555320336759 px, identical to the released value. Reviewer probe: /workspace/scratch/review_methods/p03_probe.py.

**Scope.** Six axis views supply point votes, 24 Fibonacci views supply the held-view endpoint, and four independent calibration meshes select the baseline. Percentiles combine both directions’ boundary samples, including internal contours. Surface sampling uses area weighting and point-to-triangle distances normalized by source AABB diagonal. Only twelve deliberately parameterized test meshes across four fixed families enter uncertainty; the interval is strictly descriptive of this design. It cannot establish behavior for imported arbitrary or self-intersecting objects, material/shading quality, or perspective rendering. Full-benchmark measurements are reproducible. A stand-alone exact replay of the surface measurement still needs correction.

## Final independent recheck · 2026-12-01 · PASS

Reviewer /root/review_methods, no implementation participation. Release candidate efcdd596e4351cc03fce1030203e28e9b51252a7, project tree 3c7211ac6c5931cdddb5804385ec88b8ed9ed6fe. Fresh checkout of exact blobs. My previous isolated c9db846 compare produced braid-1 seed 20261201 and surface 0.009636614485130802. I ran the identical public compare in the final checkout and obtained seed 20261202 and surface 0.009593554787831207, exactly matching the bench row now. Held-view error stayed 5.60046567451747 px.

```sh
export OPENBLAS_NUM_THREADS=1
d=$(mktemp -d)
python -B silhouette.py compare --family braid --variant 1 --out "$d/one"
python -B silhouette.py bench --out "$d/bench"
python -B transfer.py --out "$d/transfer"
diff -rq evidence "$d/bench"
diff -rq transfer-evidence "$d/transfer"
python -B reviews/methods_probe.py
python -B -m unittest -q
```

All six full benchmark artifacts, including the ZIP container, and all five transfer artifacts reproduced byte-for-byte. In 864 held-view transfer rows, each rotated arm used the same per-mesh, per-view free comparator and every canonical measurement matched V1. Independent Rodrigues rotations and dot products put the closest evaluation directions at 6.5274181°, 9.1092717° and 12.9197121° for canonical, tilt31 and tilt67. The per-mesh locked-ID Jaccard means were 1.00, 0.05 and 0.00; 7, 9 and 6 of the twelve meshes respectively had higher outline error than free. Mean relative gains were +0.1989%, −3.6937% and +0.5148%. Fixed geometry, held directions, lock count, surface seed and loads make the camera-frame comparison interpretable. Camera choices are deliberately fixed rather than a sample from a camera population. My independent half-plane rasterizer plus KD-tree again recovered 6.324555320336759 px on the occluded knot; all 14 unit tests passed. Original individual replay issue closed.
