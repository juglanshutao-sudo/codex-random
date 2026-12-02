# Iteration evidence

- 2026-12-02 UTC · V0. Ran `python3 probe.py` on a deliberately unbalanced pair of groups before the full implementation. It matched the hand-derived crude difference, decomposition closure and both opposite-sign completions. [Probe](../probe.py) · [stdout](../data/probe.txt)
- 2026-12-02 UTC · V1. Implemented exact CSV audits, independently formulated integer oracle, endpoint substitution and two callable baselines. Ran both sample inputs, then `python3 -B reversal.py study data` and `python3 -B -m unittest -v`. All 7 focused tests passed, including enumeration of the 64 masks on an unequal-weight table. Recorded all 7,500 configurations, including 2,500 failures of the zero-fill baseline. [Results](RESEARCH.md)
