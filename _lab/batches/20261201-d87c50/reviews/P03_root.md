# Arc Calipers · independent reproduction

Reviewer /root, batch coordinator, with no development role on this project. Reviewed V1 source at a41e7f3f312614de594fba005d7d682b4056be97 on Linux and Python 3.12.14. Fresh outputs were generated in temporary directories.

Commands: `OPENBLAS_NUM_THREADS=1 python -B experiment.py --out NEW_DIR; cmp NEW_DIR/summary.csv evidence/summary.csv`.

Full experiment reproduced its summary byte for byte. Both methods recovered a true radius of 13.75 on six translated and rotated arcs. In the primary run, geometric estimates under translation differed by up to 2,475.35 despite tiny q95 change.

Requested refinement: Show when an apparently successful fit has a poorly identified radius. Diagnose an actual extreme sample with a line limit or comparable independent evidence.

Review status: V1 examined, independent closure pending a corrected release.
