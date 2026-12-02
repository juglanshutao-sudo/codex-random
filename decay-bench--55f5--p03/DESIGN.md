# DecayBench study design

## Decision and scope

A practitioner has a recorded room impulse response and wants to know whether a broadband reverberation estimate is credible when the microphone picked up a persistent background. A positive T20 estimate projects the decay observed between −5 and −25 dB to a 60 dB decay, in seconds. This comparison evaluates one channel at a time on an already deconvolved impulse response with the direct arrival at the beginning. It is a research screen. Frequency-band measurements, spatial averaging and standardized certification require additional procedures.

## Hypothesis frozen before implementation

For the 48 paired noisy observations below, the median absolute relative error of the candidate must be at most 75% of the baseline median on the same accepted pairs. At least 90% of all 48 must produce a candidate estimate. Both conditions must hold. Also print coverage and error for each SNR group, including the high-SNR control. Compare absolute errors against known generating RT, allowing the realization's finite-sample fluctuations to contribute. Publish every row including refusals. This local, deterministic experiment cannot establish accuracy on measured buildings.

| Parameter | Fixed design |
| --- | --- |
| Sample rate | 8000 Hz |
| True RT | 0.35, 0.7, 1.2 seconds |
| Initial SNR | 35, 42, 65 dB, defined by initial *ensemble* signal power divided by stationary noise power |
| Length | 1.8 times true RT |
| Repeats | Seeds 101–108 at every grid point, with common signal/noise draws within matched SNR comparisons |
| Excitation model | Independent zero-mean Gaussian diffuse samples scaled by an exponential amplitude envelope, plus independent Gaussian receiver noise |
| Adversaries | Silence, incomplete capture, modulated tail noise and a continuous two-slope decay |
| Primary output | One full-record Schroeder T20 and one noise-compensated T20 per observation |

Error means abs(estimate − generating RT) / generating RT. The paired comparison uses median(candidate errors) / median(baseline errors), with both medians evaluated on identical rows. Tail adversity results stay separate because two decay slopes have no unique scalar ground truth.

## Reference reading and design decisions

- The Architectural Institute of Japan's B11 worked example shows a visibly curved integrated decay in a 500 Hz band, alongside T20 and T30 regressions and an intersection correction. A long noisy tail can distort even an apparently adequate signal-to-noise ratio. This motivated using an explicit fixed capture length and reporting the fit window. Its worked example demonstrates one artificial signal rather than a coverage rate across repeated draws. [AIJ acoustic benchmark, figures 3–7](https://news-sv.aij.or.jp/kankyo/s24/benchmark/column1/column1.html)
- Guski and Vorländer compare full integration, truncation, residual correction and noise subtraction in model and measurement studies. Their method E combines all three corrections. The post-intersection energy model assumes an exponential late decay. We test this assumption with a two-slope adversary. Our simplified one-pass intersection estimate is a distinct implementation and has no ISO conformance claim. [Guski & Vorländer, 2014, sections 2–4](https://dael.euracoustics.org/bin/EAA/aaua_dl?document_id=45446)
- The pyrato implementation describes negative samplewise corrections before integration and uses the terminal 10% for an automatic power estimate. Its Lundeby implementation also exposes separate intersection failures. We retain signed corrections, guard unsupported fits and use block power from the tail, with a stability check. We implement a broadband variant without pyrato's band-dependent smoothing or iterative Lundeby fit. [pyrato energy decay API](https://pyrato.readthedocs.io/en/develop/modules/edc.html)

## Estimators and tradeoffs

The baseline sums squared amplitude backward from the last sample. A least-squares line on the normalized dB curve between the first −5 dB and first −25 dB crossings gives RT = −60 / slope. Including every recorded sample keeps the baseline reproducible and exposes the influence of noise duration.

The candidate estimates stationary noise in the tail, regresses block signal power safely above this floor and extrapolates the point where signal equals noise. It integrates signed noise-subtracted power to that point, then adds the geometric tail sum implied by the preliminary decay slope. It checks evidence that the T20 interval precedes the estimated intersection. A bare truncation could underestimate late energy, while fitting a nonlinear multiexponential model would add parameters that a short noisy recording may leave unidentified. A separate set of failure cases probes this modeling choice.

Version stages will retain reproducible commands and observations. Numerical parameters and subsequent design changes will be documented with the corresponding stage.

## Implementation plan

1. Validate the finite-tail correction algebra against the exact infinite geometric sum, retaining a no-correction control.
2. Deliver pure Python routines for a broadband T20 window, a signed corrected integral and JSON results including rejection reasons. Read linear integer PCM WAV and select a single channel. Generate deterministic simulated measurements independently of the estimators.
3. Publish the frozen grid in CSV with a machine-derived JSON verdict and a separate adverse-case table. Exercise the command line and decode a real PCM container in a reproducible test. Ask the three independent reviewers to challenge the design, implementation and reproducibility.
4. Resolve verified findings. For deeper comparison, inspect the fitted curve across subranges and expose a diagnostic that can distinguish conflicting slopes. An openly licensed single-room field recording can exercise actual file handling and model caveats without providing a calibrated truth.
