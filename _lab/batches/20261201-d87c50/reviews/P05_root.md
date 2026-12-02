# Frame Reliquary · independent reproduction

Reviewer /root, batch coordinator, with no development role on this project. Reviewed V1 source at a41e7f3f312614de594fba005d7d682b4056be97 on Linux and Python 3.12.14. Fresh outputs were generated in temporary directories.

Commands: `python -B -m unittest -v; PYTHONPATH=. python -B apng_alpha.py`.

Five tests passed. A hand-packed 1-bit two-pixel image correctly rendered both legal tRNS keys. Adding an illegal six-byte tRNS to a valid RGBA fixture still published four frames.

Requested refinement: Enforce color-model-specific PLTE/tRNS constraints and fail atomically. Deepen V3 on high-depth fidelity or independent archive verification.

Review status: V1 examined, independent closure pending a corrected release.
