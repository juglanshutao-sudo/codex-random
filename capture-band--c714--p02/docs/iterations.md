# Iteration evidence

## V0 · formulate and test the finite model

The protocol was written first. An enumerated resampling spike uses the four ordered resampling index pairs for a mixed two-trial sample. It isolates one conditional draw from the percentile rule before adding the full sweep. The next stage must weight the outer binomial count and compare Wilson.

Command: `python -B spike.py`. The captured output in [spike.txt](../evidence/spike.txt) shows counts [0,1,1,2], ideal coverage .5 and B=1 coverage .25.

## V1 · compare, reproduce and inspect

Built the exact conditional, exact finite-B order statistics, Wilson, independent simulation and sample-level exports. Ran `python -B capture.py --out evidence/main`, reopened the CSVs, and rendered the default primary sample-size figure with `python -B figure.py evidence/main evidence/coverage.png`. Corrected an unsupported Matplotlib title keyword encountered on the first render. Inspected the resulting 1440×615 chart. Ran `python -B -m unittest -v`: all five tests passed, including exhaustive ordered small resamples and independent score inversion. See [test output](../evidence/test-v1.txt), [raw data](../evidence/main) and [primary findings](results.md). Python 3.12.14, SciPy 1.17.0 and Matplotlib 3.10.8. Open issue for V3: characterize behavior when a percentile target exactly equals a conditional CDF jump, and independently audit exported data.
