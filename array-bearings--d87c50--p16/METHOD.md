# Array Bearings • experiment design

Recorded before executing the teaching scenes on 2026-12-01. Intended for an introductory digital signal processing lab using simulated microphone pressure. The learner varies array shape, tone content and sample rate, then compares measured angular power with known directions.

Azimuth points **from the array toward the source**, counterclockwise from +x. A unit direction is u = (cos θ, sin θ). The microphone at r has arrival offset τ = −r·u/c relative to the origin. For a source on +x the microphone on +x receives a crest earlier. Generate each channel by evaluating a continuous periodic sum of cosines at t−τ. Align a recorded spectrum by multiplying by exp(+i 2π f τ_candidate), average across sensors, then integrate power. Candidate selection uses the scan alone. Truth is reserved for evaluation.

**Checks chosen before the run**

1. For a +x source separated by 0.04 m along x, at 8 kHz and c = 343 m/s the second arrival should lead by 0.93294 samples. Check the phase of a 1 kHz cosine and check that source directions +y and −y on an x-axis array produce identical signals.
2. On a noncollinear aperture, a noiseless multisine on a 1° grid should peak at the injected grid angle. Repeat with the same physical aperture and frequencies at 8 and 16 kHz. Fractional delays in samples should double. Nearest-sample steering provides a crude resolution baseline.
3. For an x-axis array every angle θ shares exactly the same projected delays with −θ. With element spacing 0.1 m and frequency 3430 Hz, adjacent microphones are a wavelength apart. For θ = 60°, cos θ = 1/2. Direction cosines of ±1/2 differ by one period per element. Expect four maxima at ±60° and ±120°.
4. Placing all microphones together should yield constant angular power. Repeat on a compact noncollinear aperture to illustrate the difference between localization error and main-lobe width.
5. Independent comparison: compute the angular response from pairwise path differences and a real cosine interference sum using specified source component energies. Compare the entire noiseless curve against the result obtained from sampled pressure. An exact-grid, clean, matched-model result characterizes this simulator only.

Every sinusoid must execute an integer number of cycles in the finite analysis window and remain strictly below Nyquist. The analyzer scans the whole circle, integrating all positive DFT bins and retaining comparable local maxima within 0.1 dB of the best. This threshold is a teaching convention. Assumptions include known sound speed, a single source in the array plane, omnidirectional equal-gain microphones, synchronous sampling and free-field plane-wave propagation.
