# P01 final · Literature and scope recheck

Reviewer /root/p02. Frozen /tmp/final-review/P01, commit c631112. Linux x86_64, CPython 3.12.14. From this directory, ran the following.

```sh
sha256sum -c evidence/v3.sha256
python -B experiment.py --out /tmp/p02/p01-final/study
python -B sensitivity.py --out /tmp/p02/p01-final/sensitivity
python -B clocklab.py examples/latency-reversal.csv --quantum 1500 --horizon 6000 --out /tmp/p02/p01-final/witness
diff -qr /tmp/p02/p01-final/study evidence/study
diff -qr /tmp/p02/p01-final/sensitivity evidence/sensitivity
diff -qr /tmp/p02/p01-final/witness evidence/witness
```

All 13 final manifest entries passed, and all three output directories matched. Independent counts with csv.DictReader confirmed 24 original equal-size runs, 2 distinct offered hashes, and 24 packet-order matches. Supplementary cases have 24 different hashes and all 24 full packet-order traces match. The README now states both sample counts correctly. The original primary endpoint and unchanged raw subset remain distinguishable from the additional control.

The post-hoc quantum study keeps matched mixed/burst trace hashes and RR waiting times fixed per seed across six quanta. I counted 0, 6 and 24 seeds with greater DRR p95 than RR at 1,500, 3,000 and 6,000 bytes respectively. All 24 observations at Q=6,000 had early error 0.5. The file records 24 distinct (seed, paired workload hashes, RR p95) groups across 144 rows. The explicit queueing witness reproduces the prior independent counterexample exactly, with C waiting 299 versus 2,999. The discussion retains the finite workload and infinite-buffer simulation assumptions. These distributions support the stated findings without deriving general bounded latency or real-link performance.

Decision: **pass**. The V1 coverage issue is closed, the V3 comparison addresses the latency caveat in the cited original paper, and no additional literature or claim changes are requested.
