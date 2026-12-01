# Implementation rounds

## V0 · mechanism proof

**Question.** Can a finite bank advance beyond two octave crossings and still agree with uninterrupted synthesis after a section split? At 16 kHz the proof glides 2.464 octaves and splits at sample 26,903. We required peak split error below 1e−9 and a deliberately phase-reset counterexample above 0.1 at the split. The actual errors were 1.264e−12 and 0.811 full scale respectively. [Runnable probe](proof.py) · [raw run](evidence/v0.json)

## V1 · complete cue workflow

Built the editable score, continuous compiler, stereo WAV export, cue ledger, WAV inspector, playback-device comparison and original seven-section composition. The sample’s five controls shape the rise, narrow the stationary landing and darken the retreat. A temporary edited score was re-rendered under a changed name, duration and timbre, reopened and inspected. Automated checks also exercised invalid edits over an existing master, different block sizes, an injected seam click and a silent replacement. [End-to-end tests](test_score.py) · [raw test run](evidence/tests.txt)

The stored cue decodes to 880,000 stereo PCM16 frames at 32 kHz. The ledger matched every section, with zero clipped samples, a peak of −8.442 dBFS and left/right RMS of −16.704/−16.705 dBFS. Each of 23 FFT probes found at least two scored octave-family peaks within 38 cents. Six seam curvature ratios were at or below 0.380 against a 2.5 threshold. The rendered spectral print shows ascending parallel registers, a common horizontal landing and descending registers. [Master](examples/the-third-landing/cue.wav) · [timing](examples/the-third-landing/timing.csv) · [raw probe data](evidence/analysis.json) · [spectral print](evidence/spectral-plate.png)

FFplay 7.1.5 played the entire 27.5-second master using SDL’s disk audio device. All 880,000 frames were located contiguously, byte-for-byte, in the captured device output after its 2,048-frame lead-in. There is no physical sound endpoint in this workspace. The measurement covers the playback path through SDL and the delivered samples; subjective listening remains untested. Python 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8 produced the evidence. [Playback comparison](capture_playback.py) · [raw result](evidence/playback.json)
