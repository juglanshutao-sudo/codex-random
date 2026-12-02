# P01 final method retest

Reviewer /root/p03, frozen commit c631112, CPython 3.12.14 Linux, /tmp/final-review/P01. SHA-256 prefixes clocklab.py b7008690924a, experiment.py 9f7d69f6b07a, sensitivity.py 2f6b808f8f4b.

**Decision: accept on method and baseline fairness.** Both earlier findings have executable evidence. The two original equal-frame input hashes are reported explicitly; 24 distinct supplementary controls also agree. The quantum sweep preserves each seed's offered burst hash and RR baseline across the six settings. Independently subtracting the two p95 columns in the regenerated 144-row CSV gives Q=1500 range −6963…−2337, median −3441.5, and Q=6000 range 676…6138, median 3951. All 24 pairs reverse. The registered 24/24 primary result retains its original median gain 0.4081302. Generalization remains limited to the workloads, horizons and queue model stated in README.

Executed from the frozen directory:

```sh
python3 -B -m unittest -q
python3 -B sensitivity.py --out /tmp/ancestry-p03/p01-final-sensitivity
python3 -B experiment.py --out /tmp/ancestry-p03/p01-final-study
python3 -B clocklab.py examples/burst.csv --quantum 300 --horizon 1200 --out /tmp/ancestry-p03/p01-final-replay
diff -rq /tmp/ancestry-p03/p01-final-sensitivity evidence/sensitivity
diff -rq /tmp/ancestry-p03/p01-final-replay evidence/replay
diff -rq /tmp/ancestry-p03/p01-final-study evidence/study
```

Ten tests passed; all three regenerated export directories matched. Readback of example voice gave RR/DRR bytes 80/160 and p95 wait 1710/250.
