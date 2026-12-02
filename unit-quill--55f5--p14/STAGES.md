# Evidence by stage

## V0 — exact algebra and contradiction certificates

The risk was reporting a specific dimension for an underdetermined model, or blaming rows that cannot actually imply a contradiction. Implemented exact reduction with simultaneous provenance tracking. Before using it in the compiler, ran `python3 -B oracle.py` over all 729 assignments of two equations' four matrix coefficients and two right-hand entries in {-1,0,1}. An independent determinant and augmented-minor classifier checked statuses, Cramer's rule checked unique values, concrete substitutions and nullity checked families, and recombination of original rows checked each conflict.

Observed 432 unique, 97 parametric and 200 inconsistent cases. [Raw counts](evidence/v0-oracle.json). This bounded exhaustive test uses one base component and at most two variables.

## V1 — source model to inference report

Added a source-positioned equation and SI annotation parser, seven-component reports, human-readable and JSON CLI, a 34-symbol unit vocabulary, rational powers and dimensionless function constraints. Compiled five complete model files through the public CLI. Four produced solutions and the intentionally inconsistent one exited 1, identifying the time annotation and both definitions of speed. The diffusion family became unique after adding seconds as an anchor. The RC circuit recovered four missing annotations.

Run `python3 -B -m unittest -v` (14 test methods, including invalid source subcases and CLI exit codes) and the five commands in [observed output](evidence/v1-models.json). Remaining limits include scale conversion, numerical validation, model derivatives and rich user-defined functions. Witnesses expose one conflict at a time. Independent review pending.
