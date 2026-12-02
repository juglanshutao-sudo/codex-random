# P15 · Cultivar Desk · Independent product review

Task 20261201-55f5acddbf-P15. Reviewer /root/systemsqa. I did not author its code, training fixtures or tests. I ran a clean git archive of commit 1c7fd651058b0112422feaf1b4ac692c76e7a6d7, project tree b9644ccd7c87d64f87b8896e74d1b34a961feb9d. Linux, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0, SQLite 3.53.1.

## Consumer workflow and independent reproduction

- `python3 -B -m unittest -v` passed 4 tests. The V0 permutation probe returned 18/24 inclusions at alpha 1/4 with ties. The seven-process evidence/workflow.py completed and reopened wine-162 with its original empty set. The p-values were 1/13, 1/15 and 1/11, and the exported evidence included 3 samples and 36 held-out predictions.
- I trained a fresh SQLite database, launched four CLI predictions on the same CSV with the same provenance concurrently, and observed one unique batch ID and one batch. Appending the first wine sample a second time to the input returned exit 2 and “CSV line 5: duplicate sample_id 'wine-15'”. The previously imported batch remained the only batch. Four concurrent CLI reviews of wine-162 produced revisions 1–4 with four preserved records after export. The serialized aggregate evaluation matched evidence/holdout.json. That tracked file contains the aggregate only. The full per-row evidence was present in the newly exported JSON.
- I fit a separate scikit-learn pipeline of StandardScaler followed by LogisticRegression on the 106 saved training indices and used its ordinary predict_proba API. From the 36 calibration rows I counted label-specific rank numerators and used rational arithmetic for the strict alpha boundary. Across all 36 held-out points all 108 p-values and all 36 sets agreed, with maximum score difference 5.56e−17. SciPy cdist against just the standardized training set reproduced all ordered triples of nearest row indices. Coverage counts were 12/12, 14/14 and 7/10. These are results for this split.
- UCI reports 178 rows, 13 measurements, three source cultivars from the same region, and class codes 1–3. The class names and the restriction on external use in the README reflect that source. The Ding et al. paper addresses small per-class calibration counts and offers a separate clustered method. The project uses direct per-label calibration and makes that choice explicit. [UCI Wine](https://archive.ics.uci.edu/dataset/109/wine) · [Ding et al.](https://papers.neurips.cc/paper_files/paper/2023/hash/cb931eddd563f8d473c355518ce8601c-Abstract-Conference.html)

## Finding and verdict

Low, original code license, owner P15 or repository owner. Dataset attribution and upstream dependency licenses are present. The project directory neither supplies nor identifies terms for reuse of its original code. State the intended terms or explicitly identify a repository license that covers it. This item concerns redistribution and does not affect the validated training or review workflow.

The normal workflow, rank sets, persisted evidence, rollback and simultaneous clients passed the checks above. I did not test changed distributions, global coverage of future samples or external teaching adoption. The project discloses self-reported reviewer names and the trust placed in the local database.

## Frozen V3 retest · 2026-12-02

I exported commit 68388b47a39f4e6377e7541a648d2a11efdaa047, tree 3fa307a654aa812254bb876544df6e3e0e8112bf. The project now includes an MIT LICENSE and README attribution separates the original code and UCI measurements. In a fresh train/predict/review/export process chain the exported provenance contained MIT, the UCI DOI, its CC BY 4.0 URL and the actual measurement-source string supplied to predict. This closes the original licensing item.

Five project tests passed. I repeated the separate scikit-learn refit and nearest-neighbor audit. Per-class coverage remained [12,14,7], the maximum probability difference was 5.56e−17 and all class ranks and neighbor triples agreed. Four simultaneous predictions again created one imported batch, a duplicate final row rolled back, and four simultaneous reviews preserved revisions 1–4.

I replayed the new queue via the public CLI with the archived source string. Its initial JSON matched evidence/v3-queue.json. Deferring wine-162 kept it at the front with the reasons empty-set and deferred. Resolving it as class_2 left two rows in the default queue. The include-resolved command showed all three, identified revision 2 and preserved the original empty prediction. No new issue found under the tested runtime and data.
