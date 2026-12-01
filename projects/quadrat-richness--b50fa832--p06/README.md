# Quadrat Richness Under Clustering

For an ecologist with 16 quadrats to place, how much does spreading them out help compared with correcting a local count for unseen species? This reproducible experiment compares the two decisions on fully known finite landscapes. Use its command-line sampler on your own complete incidence grid, or change the seed to generate another landscape with prescribed species occupancies.

**On the four prespecified compact-patch regimes, moving the plots reduced mean absolute richness error by 20.31 species. Applying classic Chao2 to the original local survey reduced it by 1.45.** The paired difference was **18.86 species** (95% map-bootstrap interval 18.42–19.28). Independently scattered occupancies and thin habitat bands reversed the comparison. All field maps, species labels, and example results in this project are simulated.

![Paired mean absolute error differences for two occupancy distributions, whiskers show 95 percent bootstrap intervals](evidence/contrasts.png)

*Each point compares stratified observed richness against nearest-plot Chao2 at equal plot count. Positive values favor the dispersed layout. Within each habitat-by-occupancy combination, uncertainty uses 32 independent maps.*

## Try a survey

Use Python 3.12 and the pinned dependencies. NumPy runs the sampler, experiment and analysis. Matplotlib is used only for the figures. Run these commands from this project directory.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python quadrat.py --map examples/meadow.csv --plots 4 --design stratified --seed 42
python quadrat.py --counts 2,9,25,50,80 --side 16 --pattern patch3 --design nearest --boundary fixed --plots 12 --seed 73
```

The first command surveys the 4 × 4 example. Its four plot coordinates detect Bellflower in two plots and Clover in one. The resulting observed richness is 2, jackknife 2.75 and Chao2 2.375, against true richness 3. Three quarters of the landscape's incidences belong to a detected species. The full JSON includes plot coordinates and frequencies for every species. [Example input](examples/meadow.csv) · [Example output](examples/meadow-survey.json)

A map CSV starts with `x,y` followed by unique species names and one 0/1 entry per species on every row. Supply every coordinate in a complete zero-based square grid, in any order. An all-zero column represents a species absent from the landscape. An all-zero map reports zero estimators and JSON `null` for fractions with a zero denominator. Missing cells, duplicate coordinates and blank incidence values are errors. The imported grid determines its own side. For generated maps, each listed count can be 0 through side². Each plot may be selected once. Choose at least two plots. Stratification requires a square plot count with its square root dividing the grid side.

## Experiment and outcomes

All main landscapes contain 48 species in 1,024 equal cells, with 3,072 total species-by-cell incidences. The two occupancy distributions fix either 64 cells per species or a geometric gradient with the same total. The patch generator accumulates randomly centered disks, thinning the final disk, while preserving each species' exact margin. Independent placement randomizes species' cells separately. Habitat bands place each species preferentially in two rows per four-row cycle, with its own random phase. The toroidal model joins opposite edges. A sensitivity run truncates both habitats and sample geometry at fixed edges. [Exact margins](examples/margins.csv) · [Preregistered design and failure rule](PREREGISTRATION.md)

Three survey designs select the nearest neighbors of a random focal plot, uniform cells without replacement, or one uniform cell in every equal square stratum. Each map gets four draws per design and plot count (4, 16, 64). Fourteen regimes × 32 independent maps × 36 surveys produced 16,128 records. A map is the independent replication unit. Errors are paired across designs on each map. Resampling whole map-level means within regimes preserves dependence among repeated surveys. The four primary regimes each get one quarter of the weight in 2,000 bootstrap draws.

| Toroidal regime, 16 plots | Layout gain | Chao2 gain | Difference (95% interval) |
|---|---:|---:|---:|
| Radius 3, equal occupancy | 24.67 | 1.94 | 22.73 (21.72–23.72) |
| Radius 3, heavy-tailed | 14.18 | 1.60 | 12.58 (11.93–13.23) |
| Radius 5, equal occupancy | 27.80 | 0.50 | 27.31 (26.69–27.91) |
| Radius 5, heavy-tailed | 14.59 | 1.77 | 12.82 (11.90–13.70) |
| **Pooled primary comparison** | **20.31** | **1.45** | **18.86 (18.42–19.28)** |

*Gains are reductions in mean absolute error (species) from the observed count on nearest plots. The difference subtracts the Chao2 gain from the layout gain. In equivalent terms, it is nearest Chao2 MAE minus stratified observed-count MAE. The positive interval meets the decision rule filed before simulation.*

In radius-3 heavy-tailed maps, mean nearest-plot raw richness fell short of truth by 39.64 species at 16 plots. Stratified raw richness fell short by 25.46. Local surveys repeatedly sampled the same patch, often producing few species detected in just one plot for Chao2 to use. The dispersed survey still left more than half the species unseen. Combining stratification with Chao2 gave MAE 14.17 in that regime. Its jackknife MAE was 15.52. On equal-margin patches the layout advantage was larger. For radius-3 heavy-tailed maps the difference grew from 4.05 at four plots to 18.09 at 64. Across the four fixed-edge sensitivity regimes at 16 plots, the contrast ranged from 12.89 to 28.41 species. [Full design-by-estimator summaries](evidence/summaries.csv) · [All contrasts and intervals](evidence/contrasts.csv)

![Locations of sixteen nearest, uniform and stratified plots on one common simulated map](evidence/surveys.png)

*Orange dots identify surveyed cells in the first replicate on toroidal radius-3, heavy-tailed map 0. The same patches underlie all three surveys. The dark cells hold more species. Blue lines mark the stratification boundaries.*

## Counterexamples and field interpretation

- On independently scattered, equal-margin species, layout gained 0.28 species and Chao2 gained 7.18. With heavy-tailed margins, the gains were 0.34 and 10.12. Conditional on any spatially distinct set of plots, independently randomized species occupancies give the same expected observed richness. The small empirical layout differences reflect finite replicates. Across thin habitat bands, Chao2 also won at 16 plots.
- A regular lattice can miss alternating habitat completely. On a two-species landscape with one species on all even rows and the other on all odd rows, the fixed 4 × 4 lattice spaced eight cells apart finds just one. Independent random placement in each of 16 square strata gives expected richness 1.99997. [Exact calculation](oracle.py)
- Frequency corrections can overshoot. The largest Chao2 was 191.44 against true richness 48 (radius-3 homogeneous uniform survey, 16 plots, map 12, replicate 3, Q1 = 26, Q2 = 2). With Q2 = 0, a radius-5 homogeneous stratified four-plot survey produced 147.25 (map 6, replicate 0). Estimates in the raw record retain these tails.
- Equal plot count can entail very different travel. In radius-3 heavy-tailed maps at 16 plots, mean nearest and stratified footprint diameters were 4.31 and 21.40 grid units. Their mean travel proxies were 16.25 and 98.99. The open greedy route starts at the smallest row-major plot index, uses nearest unvisited plots and breaks ties by lowest index. It omits field access, return travel, terrain, observation time, and optimization. Equal expenditure would require a separate experiment.

## Estimators, coverage and scope

For sample size T, let S be the number of detected species, and Q1 and Q2 count species appearing in exactly one or two sampled cells. Jackknife = S + (T−1)Q1/T. Classic Chao2 adds (T−1)Q1²/(2TQ2) to S when Q2 > 0. When Q2 = 0 it instead adds (T−1)Q1(Q1−1)/(2T). Truth is the number of nonempty species columns on the complete landscape. `species_fraction` is S/truth. `incidence_coverage` is the sum of full-map occupancies of detected species divided by all full-map incidences. These two oracle measures require a census. Individual abundance and its coverage cannot be recovered from binary plots.

The comparator uses equation 2b of Chao & Colwell. The factor (T−1)/T adjusts for sample size. Their Section 4 gives a separate finite-population model for random sampling without replacement. Our sampled fraction is 0.4–6.25% and the nearest design deliberately violates simple random placement. This experiment measures the behavior of the specified estimators under those designs. Surveys assume perfect detection, no access restrictions and stationary, artificial patch patterns. Confidence intervals describe Monte Carlo uncertainty conditional on these generators. They do not quantify uncertainty for a new field site.

## Reproduce and inspect

The archived run used CPython 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8. The following commands regenerate the numeric records in a new directory. Compare the compressed CSV with the archive to check the entire run byte by byte on that stack.

```sh
python -B -m unittest -v
python -B spike.py
python -B experiment.py --output repeat/surveys.csv.gz
python -B analyze.py --raw repeat/surveys.csv.gz --out repeat
python -B oracle.py --raw repeat/surveys.csv.gz --output repeat/oracle.csv
python -B figure.py --evidence repeat
cmp repeat/surveys.csv.gz evidence/surveys.csv.gz
```

A quick run may set `--maps 3 --reps 2`. Standard output from the full experiment, analysis, tests and oracle is archived in [evidence](evidence). The [raw CSV](evidence/surveys.csv.gz) has one row per survey, including row-major cell indices (`site = y * 32 + x`), map and survey keys, truth, estimates, signed error, absolute error (`_ae`) and absolute relative error (`_are`). The summary's `mare` averages absolute relative error. The [map-level table](evidence/map_contrasts.csv) contains the independent inputs to each bootstrap. [Primary result](evidence/primary.csv) · [Iteration log](ITERATIONS.md)

The analytical oracle uses standard-library combinations. If a species occupies K of N cells, its frequency under uniform sampling has probability C(K,j)C(N−K,T−j)/C(N,T) at j. Summing over species gives expected Q1, Q2 and S. Exhaustive enumeration of a 2-of-4 sample agreed within 1e−10. Another test compared an actual 4 × 4 CSV, all 120 pairs and the leave-one-out jackknife. Across 126 Monte Carlo-to-oracle comparisons, the largest absolute discrepancy was 0.680 species (Q1, map-level SE 0.367). The tolerance applies to exhaustive enumeration, while Monte Carlo residuals reflect random sampling. [Oracle results](evidence/oracle.csv) · [Tests](evidence/v1-tests.txt)

## Sources and reuse

- Chun-Huo Chiu (2023) distinguishes randomly sampled quadrats, incidence and sample-based abundance, and discusses aggregation in coverage estimation. This motivates reporting known incidence mass and the conditions under which it is interpretable. [Ecology 104, e4099](https://doi.org/10.1002/ecy.4099)
- Anne Chao and Robert K. Colwell (2017) give equation 2b for classic Chao2, including the no-duplicate branch, and discuss other sampling models in Section 4. Its lower-bound derivation concerns expectations under assumptions and allows particular estimates above the realized truth. [SORT 41, 3–54](https://www.idescat.cat/sort/sort411/41.1.1.chao-colwell.pdf)
- Dan McGlinn and Xiao Xiao document random, nearest-neighbor and nearest-centroid accumulation in mobr, and distinguish plot count from spatial effort. The nearest baseline here follows proximity to the original focal plot, with random ties. The paired experiment additionally isolates estimation error at fixed landscape richness. [mobr rarefaction documentation](https://search.r-project.org/CRAN/refmans/mobr/html/rarefaction.html)

The implementation, simulated data and figures were generated for this project. Sources are cited for concepts and equations. No article text, third-party code or field records are redistributed. NumPy uses the BSD 3-Clause license. Matplotlib uses the Matplotlib license, based on the Python Software Foundation license. [NumPy license](https://numpy.org/doc/stable/license.html) · [Matplotlib license](https://matplotlib.org/stable/project/license.html)

Reanalysis validates the full declared factorial design before writing results. The default uses the preregistered 32 maps, 4 repeats and seed 618273. If you deliberately generated a different design, pass its same --maps, --reps and --seed arguments to analyze.py. Removing both paired designs from even one map invalidates the archive.

## When travel consumes the survey budget

The preregistered comparison fixes the number of plots. The follow-up analysis adds an explicit price for distance: effort equals plot visits plus the chosen travel weight times the study’s open nearest-neighbour route length. For each regime, choose the layout, estimator and plot count with smallest mean absolute error on even-numbered maps among options meeting the *mean* training budget. Evaluate that choice on odd-numbered maps. The output reports realized cost, held-out error and how often a survey exceeds the planned budget. It also compares allowing all layouts to requiring each layout in turn. These held-out decisions are exploratory and do not alter the primary hypothesis.

At a budget of 32 in the heavy-tailed toroidal patch-3 regime, free travel selected stratified sampling of 16 plots with Chao2 (held-out MAE 15.86 species). At unit travel cost it selected four nearby plots with jackknife (MAE 41.48). This compares choices over the tested survey options, not globally optimal routes or field expenditure. Run `python effort.py --budgets 12 32 80 --weights 0 1/4 1`. [Full decision table](evidence/effort-frontier.csv)
