# Passage Clock independent methods review · V1

**Verdict — findings to resolve.** The nine registered results reproduce. The public custom-study CLI can certify an insufficient trajectory budget as meeting 95%. P01 owner to correct and return the two triggers for independent recheck.

**Identity and scope.** Reviewer beta, agent /root/audit_beta, 2026-12-01. A fresh archive of commit 49f8ab344a167d87fcdf8bc2fb99b00b9b8d9ee0, project passage-clock--fadabdc2--p01, Linux x86_64, CPython 3.12.14. Read the charter, model, experiment, inputs, README, stage history, test and raw tables. No edits to project files. The primary passage.py SHA-256 was 71b3e6f893db9d7a151a6ad93fe4b361ac0045733357ea85edf71e032973bf93.

## Registered results and independent method

From the project directory I ran the following. REVIEW points to this report's sibling P01-beta directory. All commands exited zero.

```sh
python3 -B verify.py
python3 -B passage.py --config study.json --out ../p01-export
python3 -B "$REVIEW/p01-check.py" . ../p01-export
python3 -B passage.py --config "$REVIEW/p01-edges.json" --out ../p01-edges
```

The project test reproduced 9 cases, 101 interior states and 36,864 paths, matching all three archived CSVs byte-for-byte. I checked the conditional-duration vector using the independently derived success-conditioned transition law P(i,j)u(j)/u(i), including holding and the two absorbing endpoints. This yields a separate time-to-absorption recurrence from the two project solvers' shared joint-moment equation. Every archived rational state passed the upper probability, unconditional time, and conditioned time equations exactly. Strict positivity on the finite chain makes those solutions unique. The rational first differences and floating tridiagonal elimination compare equivalent boundary conditions. The fair closed form and adverse drift benchmarks are appropriate controls.

The supplemental checker independently pooled all 576 batch records and recovered every empirical unconditional/conditional duration and standard error, zero-batch count, trial count, and hit count. Within each case the hashed seed IDs are distinct. The adverse width-20 run returned zero hits in 4,096 paths, 64 zero-hit batches and 3,141,249 for the 95% budget. The 95% upper bound and missing conditional statistic are appropriately distinguished. With fixed synthetic laws, the sampled means and binomial batch checks support calibration in this finite grid, with limited precision for the rarest events. Summary SHA-256 was 5b6756585ed57863f12802b0e8f600cb83d45d9d68dc0ec22fb0b4b893d9feda, batches ab40003541f99bf4be585014312d4596fbf7bdd79ad75aca99fe995873ac31f8, states 51286e5e48194111836055a27b72f047afc7ac1c80e0f1272717bb782a1037c7.

## Core finding

**Medium, custom-input integer correctness.** The n95 computation in passage.py converts the rational hit/miss probabilities to binary64, divides two binary64 logs, then takes a ceiling. The project verifies neighboring integers only on the registered grid. For width 2, start 1, hold 0, up 94999999999999999/100000000000000000, the public CLI reported 1. The exact one-trial miss probability is 5000000000000001/100000000000000000, greater than 1/20. Its square is below 1/20, so the answer is 2. This is an ordinary-sized probability, a two-edge walk and a one-versus-two-trial decision. In the homogeneous 1/3 walk at width 52 and start 1 the program reported 13491578750879516 against an independently checked minimum of 13491578750879519. At width 60 it returned 3453844160225157632 against 3453844160225157788. The supplemental script verifies both neighboring budgets using 120-digit arithmetic for these latter cases. Calculate from the exact rational probability with enough precision to certify the two neighboring integer comparisons, handling exact equality explicitly. Recheck both scales. I found no change to a numerical conclusion on the registered grid.

## Reference comparison

I opened Grinstead and Snell's absorbing-chain treatment and checked its absorption-time and exit equations against the implementation. The project additionally solves the success-conditioned duration. Rosenthal's simulator exposes the underlying homogeneous walk and adjustable bias/start/width, while the project extends those controls to heterogeneous state laws and preregistered repeated batches. NIST's Wilson and exact binomial methods use different sampling units here, 64 batches versus 4,096 trials. The code implements that distinction. These are documentation and equation comparisons. I did not execute Rosenthal's browser simulator. [Grinstead and Snell](https://math.dartmouth.edu/~prob/prob/prob.pdf) · [Rosenthal](https://probability.ca/jeff/js/gambler.html) · [NIST](https://itl.nist.gov/div898/handbook/prc/section2/prc241.htm)
