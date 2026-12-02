# Shockband
A reproducible experiment on how quickly a nominal 90% daily demand interval recovers when forecast errors suddenly triple in scale. A rolling window can learn a persistent change, yet remain needlessly wide after a short-lived disruption. See the [measured contrasts](findings.md), [protocol fixed before simulation](protocol.md), and [comparison with four papers](evidence/discovery.md).

![Finite-window expected coverage with selected simulated observations](evidence/recovery.png)

For a 49-observation window, expected coverage falls to **42.37%** on the first high-variance day. It returns to the 89–91% band on day 45 and reaches 90% on day 49. After a seven-day pulse the same window remains excessively wide for weeks. [Recovery times, derivation and simulation checks](recovery.md).

## Run
Requires Python 3.10+ and the packages in requirements.txt. From this directory:

```sh
python -m pip install -r requirements.txt
python -B rank_probe.py
python -B -m unittest -v
python -B shockband.py --output /tmp/shockband-run --paths 384 --seed 130213
python -B assess.py /tmp/shockband-run
python -B transition.py --output /tmp/shockband-run/expected.csv
python -B recovery.py /tmp/shockband-run --output /tmp/shockband-figures
python -B verify_transition.py --output /tmp/shockband-figures/independent-mc.csv
```

The experiment creates the output directory and writes its named files. Use a fresh output directory for a different seed. Standard settings use under 0.5 GB peak process memory. For a quick check use 32 paths. More paths cost both memory and time. The shipped [manifest](results/config.json) specifies the parameters used for the archived run.

## Read the experiment
Pick a scenario in [summary.csv](results/summary.csv), then compare its first week with its settled period. Coverage equals the fraction inside, width is in daily demand units, and score adds a penalty of 20 demand units per unit the outcome falls short of an endpoint. The oracle sees the true current variance. Other methods know the seasonal center, while calendar49 additionally knows the recurring weekly scale pattern. Regime transitions are hidden from those methods. See [contrasts.csv](results/contrasts.csv) for paired method differences and [daily.csv](results/daily.csv) for all 280 time-specific summaries. Intervals are repeated across days within a path, so uncertainty estimates use independent paths.

[example.csv](results/example.csv) stores observed demand and endpoints for every method in path 0. [innovations.npy](results/innovations.npy) stores all raw innovations as an unpickled numerical matrix. Read with `numpy.load(path, allow_pickle=False)`. Column 199 is the first day of evaluation. `design` in shockband.py reconstructs the mean and scales. The [compressed path metrics](results/path_metrics.csv.gz) preserve each replicate’s estimates. See [stage evidence](evidence/stages.md) for the implementation and checks.
