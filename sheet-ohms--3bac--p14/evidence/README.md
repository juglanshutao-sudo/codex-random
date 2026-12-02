# Verification record

Run these commands from the project directory.

| Stage and question | Experiment and observed outcome | Boundary |
|---|---|---|
| V0 · Can the raw exponential sum locate an extreme-contrast root? | `python3 evidence/risk_probe.py` tests 0.9×, 1× and 1.1× the constructed solution. The naive binary64 residual is zero at all three. The two-sided log comparison distinguishes the signs. [Observed output](risk_probe.txt) | Demonstrates one conditioning failure. The production implementation uses the corresponding two-sided complement directly with decimal arithmetic. |
| V1 · Can an actual CSV be reduced and reopened? | `python3 sheet_ohms.py examples/asymmetric.csv --json` reconstructs 100 Ω/□ across unequal current magnitudes and permuted terminals. Forward generator selected exponential terms 0.25 and 0.75, set Rᵢ = −100 ln(pᵢ)/π, then produced signed voltages at +1 and −0.8 mA with offsets. Tests reload and compare the [stored JSON](asymmetric.json). | Synthetic readings, one sample per file. |
| Reference-gap refinement · Can averages conceal errors? | Initial reduction checked reciprocal means. In `examples/repeat-review.csv` both reciprocal gaps are zero. Adding repeat extrema and separate V/I diagnostics detects 40% repeat spread and an 8% reversal gap. [Observed report](repeat-review.txt) | The diagnostics locate inconsistent or offset-sensitive readings. Assigning a physical cause needs more measurements. |
| External numerical comparison | `python3 -B -m evidence.foil_comparison` solves three published aluminium-foil cases and compares with their reported sheet results. Relative differences range from −0.0443% to +0.0747%. [Results and input values](foil_comparison.csv) · [Published source and license](../REFERENCES.md) | The authors report rounded central values. This compares algorithms on experimental resistance estimates and does not replay raw instrument data. |

The regression suite exercises the equal-resistance analytic solution, homogeneous scaling, extremely asymmetric manufactured roots, both terminal polarities, cyclic relabeling, three physical-data comparisons, missing rows, invalid inputs, exported JSON, and exit codes. Run `python3 -B -m unittest discover -s tests -v` to reproduce.
