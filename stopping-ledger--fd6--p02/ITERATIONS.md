# Iteration record

**V0 · 2026-12-02 UTC · substantive feasibility probe.** Before interval code, the project owner implemented the registered p=.5 counting recursion in integer arithmetic, computed both strict rejection boundaries without inversion, and ran `python3 probe.py` on CPython 3.12.14/Linux. It yielded 0.208268244496 vs 0.019701829563 and cleared both prespecified thresholds. This result addresses one null and cadence only. [Raw output](evidence/probe.txt)

**V1 · 2026-12-02 UTC · study and end-to-end replay.** The owner added endpoint inversion, an absorbing probability recursion for arbitrary allowed nulls, a common-stop decomposition, a separate exhaustive oracle, and a CSV replay. Ran `python3 experiment.py` (15 conditions, 510 look-level rows, 91 demo rows), `python3 oracle.py` (90 rational rows), and `python3 -m unittest -v` (7 tests passed). The .01 condition is a counterexample to generalizing the primary .10 threshold. [Report](REPORT.md) · [Recorded tests](evidence/tests.txt)

Open for independent review. The registered prior is fixed, and widths are compared at the terminal look; a schedule-specific multiplicity correction could quantify how much knowledge of the horizon helps.
