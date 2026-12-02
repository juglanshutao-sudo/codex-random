# P01 V1 independent methods review

Reviewer `/root/research_method` · frozen commit `56949631ef0c2dc276ecfa8d570ecc3e864dd726` · isolated tracked-blob extraction · Linux, CPython 3.12.14. I did not implement the project.

**Verdict:** revise the near-constant variance calculation. The original main-study conclusions stand in the observed replay. I derived the mixture challenge independently.

From the project root, `python verify.py` passed 54 × 5 independent quadrature comparisons, H1–H3, CLI validation and the complete 594-row replay. The sweep uses the same cell probabilities for both variance estimators, excludes the phase-one duplicate in win counts and labels its crossing brackets as sampled. Tail truncation and the floating tolerance have distinct fields. Finite population dispersion, rather than sample variance, is the estimand.

**M1. Precision loss for a narrow, off-centre two-peak distribution.** Run the following into a fresh output directory:

```sh
python phasebin.py case --shape mixture --step 5 --phase .17 --width .075 --out check-p01
python - <<'PY'
import csv, json, math
cells = list(csv.DictReader(open("check-p01/cells.csv")))
q0 = float(max(cells, key=lambda c: float(c["mass"]))["q"])
points = [(float(c["q"])-q0, float(c["mass"])) for c in cells]
mean = math.fsum(x*p for x,p in points)
print(json.load(open("check-p01/summary.json"))["rounded_variance"])
print(math.fsum(p*(x-mean)**2 for x,p in points))
mu = math.sqrt(1-.075**2)
left = sum(.25*math.erfc((z+1.65)/(math.sqrt(2)*.075)) for z in [-mu,mu])
print(25*left*(1-left))
PY
```

The ledger has mass 7.994187701226181e-19 at −4.15, 1 at .85, and 1.26e-216 at 5.85. The variance from its centred ledger is 1.9985469253065454e-17. Independently integrating the mixture below the boundary −1.65 and treating the negligible right tail as zero gives 1.998546925306457e-17. The CLI reports exactly 0.0. In `model.py:analyze`, subtracting the squared mean from the origin-based second moment cancels both leading terms. Its reported truncation bound was 1.47115e-31. The floating decision tolerance protects the winner here, and the correction still loses. A centred accumulation should recover this positive dispersion to 1e-8 relative accuracy and preserve the existing study results. This would close an actual limitation relative to the source literature's continuous-to-rounded moment calculations.
