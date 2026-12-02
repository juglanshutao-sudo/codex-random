# Station Influence / independent methods review

Reviewer `/root/methods`, replacement charter 1122, batch 20261201-2cf221aeab. I extracted the project's Git blobs at `5e5a9a6f9b822480c245aed0b14d6ac0c725a77f` to a private directory. **Accept the station-deletion methods and reported finite-panel result.** I reviewed the replacement registration, README, new implementation, rational oracle and retained raw data. The old estimator study provides no evidence for this verdict.

## Independent comparisons

I ran `./verify.sh` and `PYTHONPATH=. python /workspace/reviews/P01/station-methods-check.py` from the frozen project. Both exited 0. The second program evaluates each fitted coordinate as the maximum over left endpoints of the minimum weighted interval mean over right endpoints. It uses exact fractions and does not call the production fit or the author's partition oracle. For the rival I independently minimized the weighted loss over contiguous partitions inside the original constant pool subject to fixed neighboring fit bounds. Original, globally refitted and local survivor values, both influence scores, differences, original pool membership, radius and both maximum-influence sets matched the stored records exactly.

| Panel measure | Independent result |
|---|---:|
| Data sets / station deletions / survivor predictions | 486 / 2,430 / 9,720 |
| Deletions escaping the original pool | 167 |
| Deletions exceeding the local error tolerance | 167 |
| Deletions moving zero survivors | 739 |
| Data sets with changed winner set | 23 |
| Largest local error / greatest distance in original index steps | 2 / 4 |

The maximum local errors in the respective weight panels were 1 and 2. Both procedures use the same surviving stations and observation weights. The sample [2,10,−2,5] is separate from the registered enumeration. After deleting station 2 its best global values are [2,7.5,7.5], versus [2,5,5] under the bounded local rule. H2 is refuted on its stated finite population.

## Weighting, ties and numeric boundaries

The real `ledger.py influence` CLI processed 32 further unordered inputs (seed 1122), 2–8 irregularly spaced stations, 1–5 observations per station, and distinct readings within replicate groups. For all 158 deletions, output matched independent exact surviving fits, signed changes, ranking, propagation distance, local errors and group removal counts. This distinguishes removing an entire station from leaving out a single replicate.

A three-station response [s,0,0] gives an exact gap s/6 between the highest and the two other scores. With binary64 s=5.9999999999999995e−12 all three were marked within tolerance. With s=6.000000000000001e−12 only the first was marked. A direct rational equality case verified the inclusive 1e−12 winning-set boundary. With s equal to the smallest positive binary64 value, the CLI emitted the highest nonzero score as its exact fraction s/3. Exact sum comparisons and score ordering operate before presentation rounding.

## Resource observation

`--station` retains the full ranking and emits detailed survivors only for the selected station. The V1 implementation still retains all K(K−1) intermediate survivor tuples. In fresh Linux Python processes with monotone data y=x and the first station selected, maximum RSS at K=128, 256 and 512 was 11,904, 18,816 and 53,760 KiB. Only 127, 255 and 511 detailed survivors were emitted. The small-panel conclusions stand. For a lower-memory detail mode, consume one deletion at a time, retain summaries for sorting and retain survivor details only for the selected coordinate. Acceptance for that enhancement would compare every field against the corresponding full run and measure peak storage on increasing K.
