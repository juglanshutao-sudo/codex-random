# The Last Seat

**How many people would have to move between two state population counts to change one House seat?** Using the official 2020 apportionment populations, the minimum is **20 from Minnesota to New York**. Minnesota goes from eight seats to seven, New York from 26 to 27. Every one of the 2,450 directed transfers leaves the allocation intact through 19 people. Increasing just New York's count takes **89** people. These are different interventions on the same table.

仅比较最后获得席位和第一个落选的州，并不能保证找到最小转移量。项目给出精确的整数阈值、反例、逐路线下界核验和可复现的实验记录。

## Run an audit

Python 3.10+ with the standard library is sufficient for the CLI, experiments and tests. Run commands from this directory. All input data for reproduction are included.

```sh
python lastseat.py data/census2020.csv --house 435
python lastseat.py data/strict-counterexample.csv --house 8 --ledger /tmp/seat-ledger.csv --pairs /tmp/seat-routes.csv
python -m unittest -v
python experiment.py --out /tmp/last-seat-study
```

Supply a UTF-8 CSV with unique `state` names and positive integer `population` values without grouping commas. Extra columns are permitted. One seat is guaranteed per row. **Earlier input rows win exact ties**. Reordering a table can change its answer. This tie convention is a modeling choice. Transfers conserve the sum, involve two distinct states, and leave the donor at least one person.

The JSON gives the baseline seat vector, exact minimum, one witness, squared priorities at the crossing and a lower-bound certificate. When several witnesses tie, the earliest donor and then earliest recipient row is selected. A null radius means all legal transfers preserve the allocation. The optional ledger lists competitive awards in order. The route CSV gives two thresholds per physical route: the earliest change anywhere in the allocation and the earliest direct crossover between those two states. An empty cell means no such crossing is reachable within the donor's capacity. The JSON also gives the globally smallest one-state addition and the adjacent-pair shortcut.

### Work through a strict counterexample

For populations A=3, B=10, C=8 and eight seats, the seat vector is (1,4,3). B's fourth seat has squared priority 100/12. C's fourth is the strongest excluded one at 64/12. Transferring one from B to C creates an exact tie at 81/12, which B wins by row order. The shortcut therefore reports two. Transferring one from B to A gives populations (4,9,8). A's second-seat priority squared is 16/2, above B's fourth at 81/12. The resulting vector is (2,3,3). No smaller positive integer exists.

## Why the certificate works

For population p, the k-th seat has squared priority p²/[k(k−1)] for k≥2. Squaring preserves order. A heap awards seats by decreasing exact rational priority and input row. In any state the priorities strictly decrease with seat number. An allocation is therefore correct exactly when its weakest awarded competitive seat precedes its strongest excluded next seat. Guaranteed seats require no comparison.

Fix donor D and recipient R. Only a previously awarded D seat becoming weaker or an excluded R seat becoming stronger can introduce an inversion. There are at most three candidate comparisons:

1. D's last awarded competitive seat against R's next seat.
2. D's last competitive seat against the strongest excluded seat of an unchanged state.
3. The weakest awarded competitive seat of an unchanged state against R's next seat.

Skip a comparison when its awarded or excluded candidate does not exist. Other changes strengthen an awarded seat, weaken an excluded seat, or leave the pair fixed. Comparisons between seats of the same state preserve their ordering. In each candidate comparison, the challenger's priority is nondecreasing and the incumbent's is nonincreasing. Once a crossover occurs it persists. The solver compares integer cross-products with tie order and binary-searches through donor population minus one. Minimizing over all physical routes gives a global witness, including cases where an unchanged state loses or gains the seat.

The lower-bound check uses separate code to form **all** states' frontier priorities after moving min(radius−1, donor capacity) on **each** route. A valid frontier at that endpoint rules out every earlier crossing by monotonicity. If the radius is infinite, every endpoint is the donor's capacity. The upper bound comes from full reapportionment at the reported witness. With s states, H seats and largest population P, the heap costs O((H−s) log s + s) priority operations. Finding thresholds costs O(s² log P + s log s) operations. The separate certificate uses O(s³) exact comparisons. Bit costs grow with input size. The route table contains s(s−1) rows, while the optional priority ledger contains H−s awards. In-memory route storage grows quadratically in s; ledger storage follows the number of competitive awards.

## Preregistered experiment

The [frozen plan](PREREGISTRATION.md) sets the metric and zero-disagreement threshold. The oracle independently sorts every feasible candidate seat in exact arithmetic after each integer transfer. It stops at the first changed seat vector. The engine and the direct-crossover minimum both agreed with all **29,898** oracle values. This is empirical evidence for the direct minimum on these cases. The general certificate uses all three comparisons above.

| Family | Cases | Boundary matches | Finite overestimates | Same-state boundary |
|---|---:|---:|---:|---:|
| All labeled triples in 2–18, houses 4–9 | 29,478 | 24,569 | 454 | 4,455 |
| Equal, 4–10 states | 140 | 140 | 0 | 0 |
| Near-equal, 4–10 states | 140 | 140 | 0 | 0 |
| Skewed, 4–10 states | 140 | 71 | 0 | 69 |

Among grid cases with a legal, distinct boundary pair, **454 / 25,023 (1.81%)** gave a finite overestimate. In another 4,455 grid cases both boundary entries belonged to the same state, so no corresponding transfer existed. Grid radii ranged from one to nine. One seeded near-equal case had no legal flip. These frequencies describe a finite grid and specified generators. They cannot estimate the chance of census errors or changes in representation.

![Boundary outcomes and distribution of the smallest transfer on synthetic cases](evidence/study.png)

[Per-case observations, gzipped CSV](evidence/cases.csv.gz) · [Histograms, generator-family totals and examples](evidence/study.json) · [2020 certificate and witness](evidence/official_audit.json) · [All 2020 transfer thresholds](evidence/official_routes.csv) · [385 awarded competitive seats](evidence/official_ledger.csv) · [Verification output](evidence/tests.txt) · [Iteration record](ITERATIONS.md)

## Official data and reproduction

1. The Census Bureau describes the geometric-mean priorities and automatic first seats. We implement the same allocation objective and model changes to its population inputs. [How Apportionment Is Calculated](https://www.census.gov/newsroom/blogs/random-samplings/2021/04/how-apportionment-is-calculated.html)
2. Census Table 1 supplies 50 apportionment populations totaling 331,108,434 and all 435 state seats. These counts include certain overseas personnel and dependents allocated to home states. The table excludes DC and Puerto Rico. All 50 computed seat counts agree. [Results and table definitions](https://www.census.gov/data/tables/2020/dec/2020-apportionment-data.html) · [Table 1 PDF](https://www2.census.gov/programs-surveys/decennial/2020/data/apportionment/apportionment-2020-table01.pdf)
3. The priority PDF gives every rank from 51 through 445. The program matches the state, state-seat number and national rank for all 395 entries. The largest absolute difference from the printed decimal priority was below 0.00000024. Ranks 435–437 are Minnesota, New York and Ohio. The PDF supplies a continuous ranking, while a transfer margin also depends on how each state's priority changes per person. [Priority Values for 2020 Census Apportionment](https://www2.census.gov/programs-surveys/decennial/2020/data/apportionment/2020PriorityValues.pdf)

The two Census CSVs contain public-domain US federal government data, extracted from those PDFs with their original numbers and ordering. The strict counterexample and generated study cases are synthetic. To re-extract, download the two linked PDFs under their original filenames into one directory. The extractor checks SHA-256 against the pinned originals and requires Poppler's `pdftotext`.

```sh
python refresh_data.py /path/to/official-pdfs --out /tmp/last-seat-data
diff -u data/census2020.csv /tmp/last-seat-data/census2020.csv
diff -u data/published_priorities.csv /tmp/last-seat-data/published_priorities.csv
python spike.py
```

The optional plot script was run with matplotlib 3.10.8. Render the figure from a reproduced study using `python figure.py --study /tmp/last-seat-study/study.json --out /tmp/study.png`. The study models one directed transfer or one addition at a time. Splitting changes among multiple states, alternate tie policies and individual-level geographic uncertainty are outside the tested model.

## Verify a radius after the fact

Run `python verify_radius.py data/census2020.csv evidence/official_audit.json`. A receiver can check the transfer result against the original population CSV without running the producer’s heap allocator or its binary-search crossing solver. The verifier checks the reported seat vector using the weakest held and strongest excluded priorities with exact arithmetic. On each directed route it tests the furthest population transfer strictly below the claimed radius (capped by donor capacity), then validates the witness allocation at the radius. For a null radius it checks every route's capacity endpoint. The monotonicity argument above covers intermediate transfers. This checker certifies the transfer radius and changes in seats; ancillary priority printouts and the addition-only claim have their own reproduction commands. [Verifier results](evidence/v3-verify.txt)
