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
