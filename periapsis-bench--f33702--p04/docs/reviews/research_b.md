# P04 · independent reproduction and counterexample review

Reviewer `/root/research_review_b` had no authorship in P04. Immutable revision `aa46ceb3e3acbdc21df5500d9d19e1f7235106ce`. Environment: CPython 3.12.14, mpmath 1.3.0 and standard-library Decimal at 125 digits for an independent error bound.

```sh
python -B -m unittest -q
python -B bench.py study --out /tmp/research-b-p04-study
python -B stress.py --out /tmp/research-b-p04-stress
python -B bench.py sign 0x1.fffffffffffffp-1 0x1.658b42bc95019p-6 0.51 > /tmp/research-b-p04-sign.json
python -B /path/to/research_b_oracle.py /tmp/research-b-p04-stress /tmp/research-b-p04-sign.json
```

The eight author tests passed. Reproduced the 40 matched grid conditions, median counts 6/2/53 for mean/cubic/bisection, 22 loose-residual angle-error witnesses, and the worst direction error of 2.799910867384321 rad. The stress run gave 4 basic bisection limits in 91 cases and no limits for the tight variant. I independently computed the sign at the documented trial angle using an exact rational linear term and a Decimal alternating series for E−sin E, obtaining −8.0237542150502031729381 × 10⁻¹⁹ versus the binary64 value +2.4286128663675299 × 10⁻¹⁷. The documentation appropriately limits bracket containment.

**Finding requiring repair in this revision.** The pressure table exaggerates eccentric-anomaly errors at very small mean anomaly. From f′(E) = (1−e) + e(1−cos E) ≥ 1−e, the root distance is bounded above by |f(E)|/(1−e). Using that interval to bound the maximum and minimum derivative gives independent upper and lower error limits with the mean-value theorem. The attached [probe](research_b_oracle.py) checks both limits for all 182 rows. It reproduces all published decimal residuals to better than 2 × 10⁻¹⁶ relative, yet 28 published E_error values fall outside the error bounds. At k=8 and M=10⁻⁸⁰, both methods return a solution whose true error is about 7.13032 × 10⁻²³². The recorded E_error is 4.02760 × 10⁻¹⁶⁷. At M=10⁻¹⁶⁰ the true error rounds to zero in binary64, whereas the reported 4.02250 × 10⁻²⁴⁷ is representable. The fixed precision used to compute the root cannot consistently resolve the small cubic correction to the linear solution. The published work-count improvement and the preregistered 40-point results both survive this counterexample. Fix the measurement of root error and regenerate the affected evidence. Independent recheck pending.

## Recheck after the independent finding

I reviewed the fixed implementation at `131027a8c43dc6aa970fbd98a16e4e4cb32707c0` on the same environment. It scales the precision of the reference and metrics with the input exponent and retains a decimal E-error field below the binary64 range. I ran `python -B -m unittest -q` (9 tests), the study, stress and sign commands above with fresh output directories, and compared their runs.csv, sensitivity.csv, summary.json and bracket_stress.csv against this revision. All four matched byte-for-byte.

I ran `python -B research_b_oracle.py /tmp/research-b-fixed-p04-stress /tmp/research-b-fixed-sign.json` using the regenerated output. All 182 root errors agreed with the independent inverse-residual bounds, including every added decimal E-error at subnormal inputs; **0 outside**, down from 28. The original sign witness still has opposite signs in double precision and in the independent series. My [separate Decimal Newton and half-angle implementation](research_b_grid.py), run as `python -B research_b_grid.py /tmp/research-b-fixed-p04-study/runs.csv`, verified all 40 primary loose-solver angles within 10⁻¹⁵ rad and recovered all 22 witnesses, with a maximum of 2.799910867384321 rad. Median evaluation counts were 6, 2, 53 and 2 (mean, cubic, basic bisection, loose).

**Final disposition: repaired and independently reproduced.** Accepted for the finite published grid, stress table and concrete rounded-sign counterexample at the revised hash. These checks give no population incidence or elapsed-time estimate.
