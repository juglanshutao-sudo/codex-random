# Independent C plan before reruns

Reviewer `/root/research_c`, no implementation or A/B participation. Bindings in source-manifest.json.

Execute all tests, full V1 calibration (72 parameter/case runs) and holdout (48 method/case runs), all 30 V3 paired trajectories, and a new poll CLI MP4. Independently reconstruct the tuner from calibration only. Re-execute every legacy and V3 trajectory, record raw joint/target paths, and recompute FK with complex rotations, realized speed/acceleration, RMS and final errors, distances, saturation and damping diagnostics. Check equal per-case weighting and holdout/calibration input separation. No holdout values may change selected parameters.

Instrument actual control/escape FK calls and SVD calls. For all V3 candidate events independently reconstruct clipped null directions using I−J^+J, evaluate their nonlinear FK distances, check acceptance against both current and baseline postures, and retain attempts/skips/rejections/extra FK. The policy and bounded constraints must be identical across all three controllers.

Preselected falsification: a reachable inward target at radius 0.999995 m, exact straight q0, with the fixed 0.05-rad poll can exhaust its 12-direction budget without accepting an action. Exhibit a feasible folded posture independently. Lack of motion cannot mean unreachable. Also retain nonmonotonic later errors, velocity/acceleration peaks, and far holdout's zero adaptive damping. Open actual new replay frames after decoding; no real-time playback claim will be made.

Initial opened image: evidence/escape/radial.png. Three panels visibly show stationary 50-mm observe baselines, a common poll response that initially overshoots to roughly 56–58 mm, then decays. The controller labels, distance axis in millimetres and time axis in seconds are clear. Thus the displayed result itself contradicts any full-trajectory monotonicity claim; a final error improvement is a narrower statement.
