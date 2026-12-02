# Owner report · V1

Frozen protocol, design rationale and three source attributions are in design.md. Controller: singularity_route/{model,control}.py. Frozen experiment: study.py. CLI and renders: __main__.py and visual.py. Inputs: examples/{arm.json,path.csv}. Full commands and units: ../README.md.

## Evidence

- python -m unittest discover -s tests -v → four tests passed; evidence/test-results.txt. Known geometry plus finite differences at three configurations, normal-equation DLS oracle, exactly singular direction and common velocity/position box, real CLI reopening 80 CSV rows and 81 SVG poses.
- python -m singularity_route track examples/arm.json examples/path.csv --out evidence/demo --mp4 → RMS 0.0134276181 m, peak 8.54973636 rad/s², length ratio 0.91570066. FFprobe read H.264, 80 frames, 2.000 s.
- python -m singularity_route study --out evidence/study → 72 calibration rows, 48 holdout rows, selected.json, results.json, pareto.png. Running again into a fresh directory and diffing all five files produced no differences.
- Opened the produced frame.png and pareto.png. The two poses and executed/target trace are visible; the far group shows coincident adaptive/pseudoinverse markers. Scientific renders, no browser screenshot. SVG animation structure checked, browser playback unverified.

## Results and scope

Near: fixed mean RMS 0.197475 mm versus adaptive 0.265188 mm; mean peak 16.3481 versus 16.1914 rad/s². H1 rejected on both preregistered conditions. Far: adaptive and pseudoinverse both 0.078680 mm, H2 passed for these conditions. Outer-boundary violations: descriptive only. Fixed vs adaptive traveled 1.490 vs 0.956 times reference length, emphasizing that smoothing and path progress need joint inspection. Reported peak includes initial acceleration from rest; tests do not isolate entry transients. Independent evaluation of other initial branches and disturbance seeds is outside these finite grids. No claim to novel IK, real-time hardware, or general safety.

V2 awaits three independent reviews. A useful V3 would separately preregister matched executed-speed comparisons to isolate contributions from slowing down; it is not part of the reported primary experiment.

## V2 and V3 · current owner handoff

B passed the finite V1 study at commit ddd10428c8d7a42657bc450044866d9b9a3cea34, source digest 219617cd0c639bc5af1cf1f5cb3d211707625eb48c7ecc20e469360b38197e6c. These identifiers describe historical V1 only. No Important/Critical change requested in that review. V2 recorded the reproduced 50 mm stationary boundary and the observation that far-group H2 has zero active damping. A/C and renewed B review of V3 are pending.

V3 targets P04-B-OBS-001. Frozen scope is docs/escape-protocol.md. A finite, budgeted null-direction search is implemented in singularity_route/escape.py and paired in escape_study.py. Original behavior remains selectable without any policy. Inputs, outputs, expenses, and conditions of all 30 trials: evidence/escape. Example CLI output and one standalone MP4: evidence/escape-cli. Run commands are in README. This is targeted follow-up on a known failure.

- Six tests passed, including independent trigonometric reachability witness, physical-unit scaling, velocity/position consistency, observed FK/SVD call counts and a partial budget. evidence/v3-tests.txt retains full output. Recreated both complete studies in fresh directories: zero file differences versus stored outputs. Default study still gives H1=false, H2=true.
- Exact radial target: baseline 50.000 mm terminal residual; with one accepted step, terminal pinv/fixed/adaptive errors 0.429/0.418/0.429 mm. All meet the prespecified 50% reduction. Cost: one nominal FK plus six probe FK, five evaluated alternatives discarded, no extra SVD, identical budgets. Peak speed 2 rad/s; peak acceleration 32 rad/s². Poll acceptance certifies the selected step only. Subsequent baseline clipping produced a transient above 50 mm and executed endpoint path length >2× reference.
- Rotated target differs: even observe-only fixed damping escapes numerically and reaches 2.664 mm. Exact straight stationarity need not survive floating-point rotation and repeated iterations. Poll reaches 0.122–0.207 mm across methods. Tight and outward cases consume all 12 attempts and accept zero; ordinary circle has zero triggered steps and identical paired motion.
- Opened both radial.png and known/frame.png. The latter shows a bent intermediate pose off the ideal radial path; the former exposes the transient. Browser animation remains unverified. This finite experiment does not establish reachability classification, global convergence, matched executed speeds, or performance on hardware.
