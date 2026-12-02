# Iteration evidence

## V0 · formulate and test the finite model

The protocol was written first. An enumerated resampling spike uses the four ordered resampling index pairs for a mixed two-trial sample. It isolates one conditional draw from the percentile rule before adding the full sweep. The next stage must weight the outer binomial count and compare Wilson.

Command: `python -B spike.py`. The captured output in [spike.txt](../evidence/spike.txt) shows counts [0,1,1,2], ideal coverage .5 and B=1 coverage .25.

## V1 · compare, reproduce and inspect

Built the exact conditional, exact finite-B order statistics, Wilson, independent simulation and sample-level exports. Ran `python -B capture.py --out evidence/main`, reopened the CSVs, and rendered the default primary sample-size figure with `python -B figure.py evidence/main evidence/coverage.png`. Corrected an unsupported Matplotlib title keyword encountered on the first render. Inspected the resulting 1440×615 chart. Ran `python -B -m unittest -v`: all five tests passed, including exhaustive ordered small resamples and independent score inversion. See [test output](../evidence/test-v1.txt), [raw data](../evidence/main) and [primary findings](results.md). Python 3.12.14, SciPy 1.17.0 and Matplotlib 3.10.8. Open issue for V3: characterize behavior when a percentile target exactly equals a conditional CDF jump, and independently audit exported data.

## V3 · stress-test the quantile interpretation and replay the artifacts

After freezing V1, specified the [tie and control predictions](tie-protocol.md) before running either condition. Added both reproducible exports and an audit CLI that reads the exported data without importing the experiment implementation. It recomputes the binomial order law with a separate SciPy binomial API and verifies the Monte Carlo mean/SE from recorded intervals. Added a corruption test and a near-boundary Wilson test. Switched Wilson inclusion to exact arithmetic in the truth parameter, with the normal quantile rounded to binary precision. Made plotted symbols at overlapping points individually visible.

Ran the two follow-up commands from the README, followed by `python -B audit.py evidence/main evidence/tie evidence/control`, `python -B -m unittest -v`, and an isolated default replay with byte comparison of all four output files. All 236 summaries reconstructed across the three exports, the six tests passed, and the default replay was byte-identical. Inspected the rendered plot after changing the symbols. [Test output](../evidence/test-v3.txt) · [Audit output](../evidence/audit.txt) · [Observed counterexample](ties.md).

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `1df8ae1d9e72b810c78f87cd899eea21fc7981ed`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
