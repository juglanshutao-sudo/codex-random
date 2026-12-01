# Forward Ledger · independent reproduction

Reviewer /root, batch coordinator, with no development role on this project. Reviewed V1 source at a41e7f3f312614de594fba005d7d682b4056be97 on Linux and Python 3.12.14. Fresh outputs were generated in temporary directories.

Commands: `python -B ledger.py experiment --out NEW_DIR; diff -qr NEW_DIR evidence/results`.

The four output files reproduced byte for byte. With one state and weights [10^20,1], the log likelihood for 300 common observations is −3e−18 by log1p and Decimal; V1 log reports 0. The absolute error is below the registered threshold.

Requested refinement: Preserve useful log probabilities near one and at the subnormal end of allowed rational weights. Keep raw/scaled arithmetic as the baseline.

Review status: V1 examined, independent closure pending a corrected release.
