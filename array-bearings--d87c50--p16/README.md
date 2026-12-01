# Array Bearings

Find the bearing of a synthetic classroom sound from the sampled pressure at several microphones. A peak can coincide with the injected angle while three other directions explain the same data. The supplied lesson lets signal-processing students see that ambiguity directly and reproduce it by changing geometry or pitch.

![Four equally plausible bearings for the same pure tone](evidence/classroom/line-whistle/response.png)

## Run the lesson

Use Python 3 with NumPy, Matplotlib and Pillow. The original run used Python 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8. Pillow decodes the saved plots in the verifier. No network, sound card or microphone is required. Run these commands from this directory.

```sh
python bearings.py examples/classroom.json --out run
python verify.py run
python probe.py
```

Open `run/line-whistle/response.png` and compare it with `run/line-chord/response.png`. Both arrays are straight. The chord leaves two mirror directions. The 3,430 Hz whistle adds two equal-power directions because the 10 cm sensor spacing is one wavelength at 343 m/s. The deterministic representative is −120° for truth +60°, a 180° error, even though the true direction is among the candidates.

## Read the six experiments

| Scene | Known source | Recovered candidates | Interpretation |
| --- | ---: | --- | --- |
| board-8k | +37° | +37° | Five noncollinear microphones. The arrival span is 1.984 samples. |
| board-16k | +37° | +37° | Same geometry, spectrum and duration. The sample span doubles to 3.968. Nearest-sample steering gives a plateau from +33° through +36°. |
| line-chord | +60° | −60°, +60° | All microphone positions have y = 0, so reflection across the x axis preserves every delay. |
| line-whistle | +60° | −120°, −60°, +60°, +120° | One cycle per adjacent microphone creates two additional equal maxima. |
| compact-8k | +37° | +37° | Scaling the board by ¼ retains the peak. All 360° now lie within half power, compared with 105° for the original board. |
| zero-aperture | +37° | none | Coincident microphones have no directional information. The scan is flat. |

Angles point from the array toward the source, counterclockwise from +x. The arrow in the geometry plot shows this direction. A microphone closer to the source receives its signal earlier. Pressure is in arbitrary linear units and power is mean-squared pressure. A dot marks each local maximum within 0.1 dB of the global maximum. The JSON gives the representative with its circular error and the distance to the nearest candidate. These answer different questions in ambiguous scenes. The total angular measure above half power includes every lobe. It is a sampled extent rather than a confidence interval.

## Change the experiment

Copy [the scene sheet](examples/classroom.json). Define array entries as ordered pairs of x and y coordinates in metres, matching microphone row order in the saved signals. Each source component is `[frequency_hz, peak_amplitude, phase_radians]`. A scene names one array and one signal, and supplies an angle, integer sample rate and output id. Each frequency must be below half the rate and complete a whole number of cycles in the chosen duration. The scan step in degrees must divide 360.

1. Rotate the board case to −173°. Predict its peak before running.
2. Move one microphone off the line and see which of the four whistle peaks survive.
3. Try 37.4° on the 1° grid, then reduce the step to 0.25°. Compare circular error and angular width.
4. Try a 4000 Hz whistle at 8000 samples/s. The CLI reports the Nyquist violation.

The verifier checks the supplied classroom sheet. Use each custom run's scan and summary for your own configuration. Each output folder contains `pressure.npy` (microphones × frames, float64), `microphones.wav` (interleaved PCM16 with common gain preserved), `scan.csv` (fractional, integer and analytic power per angle) and `response.png`. The top-level `results.json` includes known truth, chosen estimates, fractional span, aperture, PCM conversion and relative curve error. The largest curve error across these six noiseless cases was 1.45 × 10⁻¹⁴ after rounding upward.

## Model and evidence

The synthesized chord spans 420–3,110 Hz across six deterministic tones. A continuous-time multisine creates different microphone sample streams even for sub-sample delays. The estimator only receives those samples, positions, candidate grid, sound speed and sample rate. Phase rotation in the DFT implements fractional alignment exactly for the periodic model. The rounded comparison snaps steering delays to the nearest sample relative to the specified origin. Numerical power below 10⁻²⁴ of the strongest frequency-bin power is discarded.

The experiment assumes a single, stationary, horizontal far-field source, matched sound speed and synchronized omnidirectional microphones in a reflection-free room. These runs cover deterministic synthetic pressures without hardware calibration error or background noise. See the [prespecified equations and checks](METHOD.md), [inspected references](REFERENCES.md), [iteration ledger](ROUNDS.md) and [raw runs](evidence/classroom/).
