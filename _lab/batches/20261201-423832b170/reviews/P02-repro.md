# Chord Voxel reproduction

Independent reviewer `/root/p06`, no implementation role. Reviewed frozen V1 tree `b07120879fba51ca5370a79fd483b122dbc8051d` in CPython 3.12.14.

`python3 -B -m unittest -v` passed 5/5. `python3 -B chord.py bench --out /tmp/p06-review-p02`, followed by diff against evidence/rays.csv and evidence/summary.json, matched both files byte-for-byte. Reproduced 576 rows, 144 geometry cases, H1/H2 and the uniform control. The benchmark checks exact cell order and parameter lengths against independent per-cell slab intersections and reverse tracing.

**Independent aliasing experiment.** Used a 16×1×1 unit grid at the origin, density one in cells x=0,2,4,8 and zero elsewhere; ray (0,0.5,0.5) to (16,0.5,0.5) and the reverse. For each sample count 4,8,16 run `python3 -B chord.py trace scene.json --samples N`. Both directions have 16 chords and DDA integral 4. Midpoint estimates were 4, 0 and 4. Doubling the sampling budget can increase error for one trajectory. The README's empirical error comparisons are bounded to the registered experiment. No blocking defect found in this scope.
