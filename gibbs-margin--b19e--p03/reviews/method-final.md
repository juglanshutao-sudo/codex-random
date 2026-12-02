# Final independent method review

Reviewer `/root/methods` reviewed `ea40b28fd999563839d94b4853930b1155092325` on 2026-12-01 from its Git archive. Owner `/root/p03`. I had no implementation role.

**Verdict — pass.** M1 is closed. Custom grid output exposes how much interpolated threshold width changes on refinement, and the continuous amplitude error bound has its own distinct interpretation.

**Original M1 demonstration.** I ran `python3 -B margin.py compare --duty 1/3 --budget 31 --points 64` and repeated it with 16384 points. Hard-cutoff width on 64 points was 0.02121594 turns; its new 2048-point check returned 0.01415962, within 6.27e−6 turns of the 16384-point 0.01415336. The Fejér widths were 0.03775691, 0.03348812 and 0.03348267 turns, respectively. The interface preserves the requested-grid measurement, resolution status and refined width.

**Independent V3 control.** I chose duty 0.417, highest harmonic 27 and 58 evaluation points, outside the evidence matrix. I bracketed each threshold and solved the complex-coefficient trigonometric polynomial directly using Brent's method. The hard-cutoff width errors before and after automatic refinement were 0.00719210 and 0.00000699 turns. The Fejér errors were 0.00615926 and 0.00000513. A separate adaptive quadrature, split at the pulse edges, agreed with the two reported integrated squared errors to within 1.31e−17. The dense-grid excursions (0.09533189 and zero) lay within their respective amplitude bounds. The bound for a twice differentiable periodic interpolant and the Parseval decomposition in the code match the README. The width refinement remains an empirical assessment.

**Research evidence.** I ran `python3 -B review_checks.py`, `python3 -B continuous_checks.py ../p03v3.csv` and `python3 -B margin.py experiment ../p03study`. The V2 JSON, 26-row V3 CSV and all five original generated artifacts matched their archives byte for byte. The original hypotheses and quadrature witness passed. My independent inverse FFT and threshold scan verified all 48 results and all ten null widths as recorded in the V1 review. I found no unresolved method or implementation issue on this revision.
