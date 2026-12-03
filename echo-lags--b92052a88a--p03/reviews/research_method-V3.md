# P03 V3 independent method check

**修正后复验。** Both V1 findings are closed. A new ambiguity in the reported Ljung–Box lag count changes the 5% decision when a reader reproduces the displayed test. Reviewer `/root/research_method`; frozen V3 `81b4d8723cb5ed3e5ad82b196e68d6cf99c4aecd`, V1 `fc6fa873b563610df78db56185bc071ca42860d1`. Independent tracked-blob extraction, Linux, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8.

I reran the exact two input generators and CLI calls in my V1 report, comparing all lag profiles. With seed 6, both integer origins (0 and 5e15) now yield raw [2,5], fitted [2,3], fitted lag 4 = .061184893176962386, and zero maximum CCF difference. Running the tiny-unit (.5e−200 noise) and normal-unit response study with the same seed produced zero sample and population profile differences and identical result dictionaries. Raw/oracle/fitted recovery counts were 1/2/2 out of three in both runs. V1 used to change the top two and crash on the tiny run. The full `python -B verify.py` run passed the 400 filter-diagnostic trials, 13,185 original rows, matched signal/calibration/audit flows, and exact seeded replays. The residual diagnostic now approaches the reference workflows for checking a fitted prewhitening filter; the observed gauge pair still lacks a known physical delay.

I opened both PNGs. The upper study plot reveals the paired lag separation. The new third panel in the real-observations figure plots ten ACFs but displays “Q(9) = 16.55”. The same label is printed by the official CLI and quoted in the README and stage notes. `echo_lags.py:inspect` and `report.py:observed_plot` use the null distribution degrees of freedom in the position conventionally used for the number of autocorrelation lags.

```sh
python echo_lags.py inspect --csv examples/delaware.csv --max-lag 8 --out river
python - <<'PY'
import csv
from scipy.stats import chi2
rows=list(csv.DictReader(open('river/input_acf.csv')))
for h in [9,10]:
    q=90*92*sum(float(r['fitted_input_residual_acf'])**2/(90-int(r['lag'])) for r in rows[:h])
    print(h, q, h-1, chi2.sf(q,h-1))
PY
```

Independent recomputation from the exported ACF yields Q(9)=16.026117888908633, adjusted df=8, p=.042007806675685724. Using all ten lags gives Q(10)=16.554451430716124, adjusted df=9, p=.05616789824332056. Reproducing the nine-lag test named in the plot therefore flags the residuals at 5%, while the implemented ten-lag test does not. The JSON and main calculation retain the correct lag count, statistic and degrees of freedom. Correct the displayed notation in CLI, PNG (including archived PNG), README and stage record by spelling out lag count and adjusted df. For a further 40-row case the algorithm uses seven lags and six df; ensure that output is labelled consistently. Then replay the above and confirm the numerical tables are preserved.
