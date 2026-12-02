# Iteration evidence

| Stage | Goal and implementation | Verification and evidence | Remaining question |
|---|---|---|---|
| V0 | Record falsifiers in protocol.md before solving. Model two cells with three explicit series resistances. | `python -B spike.py` produced arithmetic 381.096123007, harmonic and physical 198.019801980 W/m². See [raw stdout](../results/spike.txt). | Spike uses the resistance construction directly. Independently solve conservation equations to test the whole numerical path. |
| V1 | Build the tridiagonal solver, geometry-aware arithmetic/harmonic face rules, multi-case JSON input, raw tables and protocol adjudication. Run mesh sweeps, reversed endpoints, zero gradient, unequal meshes and a missed barrier. | `python -B mesh_heat.py examples/study.json --out my-study` generated 70 runs. Reopened 70 summary rows, 1,736 centre rows, 1,806 face rows. `python -B analyze.py my-study` passed eight decisions, worst scaled balance 8.45012e-13. `python -B -m unittest -v` passed six tests including an external CLI process and independent two-cell calculations. [Decision](../results/decision.txt) · [Data](../results/study/summary.csv). | Midpoint sampling misses the thin resistive layer at N=4 and N=16. A targeted geometric remedy would allow users to test how much of the error is material representation. Independent review pending. |
| V3 | Address the V1 thin-barrier failure. Add optional interface insertion, exact represented-material flux, signed error decomposition, and missed-layer diagnostics for both rules. Repeat the same five original grids with and without fitted faces. | `python -B mesh_heat.py examples/barrier.json --out my-barrier` wrote 20 runs. `python -B analyze.py my-barrier --barrier` passed 5 preregistered follow-up checks. Maximum fitted harmonic relative error was 7.12978e-13. All 8 unit/CLI tests passed. [Protocol](refinement.md) · [Decision](../results/barrier-decision.txt) · [Raw data](../results/barrier/summary.csv). | Fitting requires known interfaces, increases cell count, and can introduce narrow cells. Independent V2 review and final disposition tracked separately. |

## Review correction · persisted study validation

Independent reproduction found a NaN residual in a later CSV row could pass H4. The coordinator reproduced this with a failing CLI test. Both adjudicators now reject nonfinite values, or negative magnitudes, before reporting results. Regression inputs include NaN, infinity and a negative residual. The original study and barrier output still pass.

G2 supplied a decimal midpoint at .45 in the interval [.2, .7]. The binary refinement operation produced an adjacent, distinct float and generated a sliver with no interior coordinate. Reproduced first with a failing end-to-end solver test. The fitted mesh now snaps only a generated midpoint within one floating-point step of a declared interior interface. Base faces and physical interfaces remain explicit. The fixture passes at three levels.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `d2d9362df91333a090d0d2f58391395441927cc5`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
