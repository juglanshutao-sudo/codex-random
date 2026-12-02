# R2 methods review — P02 · Octave Trace

Target: P02, octave-trace--891262b57f--p02. Commit: b65f92fcea17b4ea8853b87d41cd0bfbfca740f3. Independent reviewer: /root/review_methods. Implementation participation: none. Environment: Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, one OpenBLAS thread. Sources and evidence were read from the directory’s exact Git blobs and run in scratch.

**Result: methods pass.** `OPENBLAS_NUM_THREADS=1 python -B experiment.py --out <new-dir>` returned 1,920 clips, 17,280 frames, 6,223 octave errors, Brier improvement −0.014436871288348665, interval [−0.021915179596837784,−0.007112768826325765], decision refuted. Every file in the regenerated evidence/main directory matched byte-for-byte (frame CSV, summary, strata, reliability table and deployment model). `python -B -m unittest -q` passed all ten tests. `python -B score.py score evidence/octave-example.wav` began with 0.064,440.3265,0.811525,scored and 0.074,440.2813,0.784036,scored.

**Independent adversarial checks.** I recalculated every strict octave label directly from rounded CSV frequency and F0, grouped the nine observations per clip, and calculated the paired difference ((p_selected−y)^2−(p_odd−y)^2). All labels matched. The output from the 1,920 groups was −0.014436871291487364. Drawing 480 clips with replacement in each family 3,000 times using independent seed 113 gave [−0.02163187,−0.00690434]. For synthetic frames (inverse,110 Hz,0 dB SNR,−30 dB odd,repeat 2,frame 8), (formant,400,10,−18,7,1), (exponential,220,20,0,4,0), I evaluated the normalized dot product at each discrete lag directly, selected the earliest qualifying local maximum and interpolated its neighbors. Frequencies were 219.646421387, 800.252196129 and 219.971005644 Hz. All three matched the tracking code within 1e−9 Hz. Replacing all samples after each frame endpoint with the constant 31 left that frame’s feature vector exactly invariant. Reviewer probe: /workspace/scratch/review_methods/p02_probe.py.

**Design and scope.** pitch.py uses independent procedural phases and noise keyed by all condition factors. experiment.py holds out one complete spectral family, selects regularization strength on repeats 6–7 of the other families, then uses non-held-out clips for refitting. Each competing model receives exactly the same frozen pitch estimates. The ordinary 1/2/3/4 and odd 1/3/5/7 harmonic comparators each receive two spectral features on top of the same YIN and NCCF features. The shuffled control reorders whole pairs of features by clip inside each split. The separately fitted deployment model is created after held-out predictions. Runtime parity is outside the registered endpoint. Brier is a proper probability score and the sampling unit is the clip; uncertainty is conditional on the fitted folds and four parametric synthetic families. Real recordings, nonstationary pitch and probability calibration outside this event mixture remain untested. No core correction requested.

## Final independent recheck · 2026-12-01 · PASS

Reviewer /root/review_methods, no implementation participation. Release candidate efcdd596e4351cc03fce1030203e28e9b51252a7, project tree ef880735695a08d6f53bee4c39e8a6cbfb161b48. Fresh checkout of exact blobs. The initial R2 pass had no outstanding defect. I independently reran V1, both V2 comparisons, V3 freezing and V3 shifted evaluation.

```sh
export OPENBLAS_NUM_THREADS=1
d=$(mktemp -d)
python -B experiment.py --out "$d/primary"
python -B diagnostics.py --out "$d/diagnostics"
python -B shifts.py freeze --out "$d/frozen"
python -B shifts.py evaluate --models "$d/frozen" --out "$d/shifts"
diff -rq evidence/main "$d/primary"
diff -rq evidence/diagnostics "$d/diagnostics"
diff -rq evidence/frozen "$d/frozen"
diff -rq evidence/shifts "$d/shifts"
python -B reviews/methods_probe.py
python -B -m unittest -q
```

All twelve files across the four result directories matched byte-for-byte. V1 retained Brier difference −0.0144368713. The exploratory joint versus ordinary improvement was +0.0068333915; matching first, last, mean and number of harmonic orders and restricting the evaluation to the 14,939 equally supported frames gave −0.0202982099. The 214 clips with zero eligible frames were excluded and counted. V3 froze model bytes before loading the new synthesis data. Each of 576 units supplied four conditions with matched phase and noise realization, nine frames each. Independent recalculation of every shifted event from frequency and all 20,736 squared errors yielded ordinary-minus-odd Brier differences +0.012964538, +0.026808229, +0.012988118 and +0.028001831 in known/white, known/pink, interpolated/white and interpolated/pink order. I verified both manifest digests and equality of the deployed odd file with V1. My paired bootstrap on the 576 units with a new seed gave known-pitch pink-minus-white odd-model Brier +0.069299890 [0.05671581,0.08251231]. The direct lag-domain NCCF cross-check and future-sample perturbations still passed. All 15 tests passed. The shift study uses four previously seen synthetic families, in contrast to V1 leave-family-out prediction, so the reversal of ranking is not an independent overturning of that V1 estimand. No core method issue remains.
