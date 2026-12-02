# P01 independent reproduction review

Reviewer: independent reproduction and counterexample reviewer, agent `/root/reproduce`. Snapshot: `7908993f516569728601acf819a6b6806ee8e62b`. I used a private copy of the extracted snapshot and ran the following from its project root. Python was CPython 3.12.14 on Linux.

## Commands and evidence

```sh
python -B -m unittest -v
python -B arc_design.py sample --span 60 --scenario site --trial 7 > sample.csv
cmp sample.csv examples/site-pair-7.csv
python -B arc_design.py sweep --out reproduced
diff -r evidence/registered reproduced
python -B design_information.py compare reproduced/pairs.csv > info.json
cmp info.json evidence/information.json
python -B design_information.py predict --span 60 --touches 32 --noise .005 --site-sd .003
sha256sum reproduced/pairs.csv reproduced/summary.csv info.json
```

All 12 tests passed with NumPy 2.3.5 and SciPy 1.17.0. The CSV, manifest, sample coordinates and analytical comparison reproduced byte for byte. There were 4,608 pairs, 512 per cell, with 9,216 successful fits. SHA-256 of the raw paired CSV was `3fe1c06654eab58bee46e885e12b18636b923906a7eaaa6e8a0516f7c3345768`, summary `73862697fd4d30ccc8dbbf035b59d916b25152df276637874da1c34991c3fa5f`, information JSON `9af33088cf1ac3b7e4a6c12ec606a5d8795a82eac8d725260e96057f9445b345`. At 60° the ideal mean losses were 0.01577688 and 0.01022844. The paired contrast interval was [−0.00385225, −0.00252583]. The site-error loss ratio was 1.565585. The prediction CLI returned crossover SD 0.0021072858944005683.

## New analytical boundary

I tested a semicircle outside the registered spans. At 180°, the midpoint's independent contribution to the local radius vanishes. The two endpoint-site means have radius weights one half each. With eight visits per endpoint, the independent variance factor is 1/16 and the site-shared factor is 1/2.

```sh
python -B -c "from design_information import variance_factors,predict; print(variance_factors('three',180,32)); print(predict(180,32,.005,.003)['three_relative_sd'])"
```

Observed factors were 0.062499999999999986 and 0.49999999999999994. The predicted SD of 0.002462214450449026 equaled the hand calculation to the displayed precision.

**Decision.** Approve reproduction for the registered bounded synthetic loss and the local prediction. Physical instrument transfer is unmeasured. No finding requires an owner, fix or retest.
