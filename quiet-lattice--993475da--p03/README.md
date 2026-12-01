# Quiet Lattice

Does adding noise to a quiet signal help an 8-bit PCM quantizer? At a 2.25 LSB peak sine, dither reduced error power in the second through ninth harmonic bins by **18.10 dB** for triangular dither and **23.15 dB** for synchronized subtractive dither. Only the latter crossed our preset 20 dB target. Both increased total error power. At 0.25 LSB, plain rounding erased the entire tone.

This experiment is for DSP students and audio engineers comparing distortion, reconstruction noise and overload. The test signal is synthesized locally with known amplitude, phase and frequency. The project studies quantization after sampling. Roomtone's reflection geometry and Paper Pianola's note synthesis address different audio tasks. Batch 20261201-993475da, project P03, owner P03.

## Listen and reproduce

The [four-way WAV](evidence/four-ways.wav) plays the source, plain rounding, triangular dither and subtractive dither in order. Each excerpt lasts 1.024 seconds and follows 250 ms of silence. All use the same listening gain, with 6,000 signed 16-bit playback units per experimental LSB. The WAV preserves the fractional reconstruction to playback precision. Measurements use float64 before this listening conversion. The [first 128 samples](evidence/sample-excerpt.csv) give the source, both random draws, stored codes, reconstructed samples, signed errors and saturation flags.

In the project directory, with Python 3.11 or newer and NumPy installed, run the commands below. Tested with Python 3.12.14 and NumPy 2.3.5.

```sh
python -m pip install -r requirements.txt
python quiet_lattice.py experiment --out reproduced
python quiet_lattice.py demo --out reproduced
python quiet_lattice.py trial --sine 2.25 --trial 0 --out reproduced/tone.csv
python quiet_lattice.py trial --dc 0.5 --trial 6 --out reproduced/dc.csv
```

Change `--seed` for a fresh draw. A trial export records every sample for every algorithm. The committed [tone trials](evidence/tone-trials.csv), [DC trials](evidence/dc-trials.csv), [pooled DC measurements](evidence/dc-pooled.csv) and [decision summary](evidence/summary.json) came from the default seed.

## Frozen experiment

The [protocol](protocol.txt) sets two quantitative predictions before the full experiment. H1 requires **both** dithers to reduce harmonic-bin power by at least 20 dB against plain rounding on the primary 2.25 LSB sine. H2 specifies absolute tolerances for conditional mean, variance and two distribution checks on 17 DC inputs.

We use a signed 8-bit midtread quantizer with step Δ = 1 LSB. It rounds x to floor(x + 0.5), then saturates to [−128,127]. The error is the decoded sample minus the original x. A saturated sample is one whose rounded integer would exceed those rails.

| Method | Encoder integer | Decode | Ideal total error under the modeled conditions |
|---|---|---|---|
| Plain rounding | Q(x) | stored integer | Deterministic for a fixed x |
| Triangular (TPDF) | Q(x + u + v) | stored integer | Zero mean, variance Δ²/4. Higher moments can depend on x |
| Subtractive uniform | Q(x + u) | stored integer − u | Uniform error independent of x, variance Δ²/12 |

Here u and v are independent, identically distributed uniforms on [−0.5, 0.5). For subtractive dither the fractional position within the rounding cell is uniform for each x. Subtracting the identical u leaves only the cell error. For TPDF the total variance is the sum of Δ²/6 from the dither and Δ²/12 from quantization under the conditions of the nonsubtractive dither theorem. The encoder and decoder must agree on every u for the subtractive prediction to apply.

Every method processes identical source samples. A shared first uniform draw pairs the two dither methods, and both use the same quantization lattice. We hold the phase, FFT length, sampling rate and transfer curve fixed. Each of 12 trials uses an independent PCG64 stream keyed by the master seed and trial number. Reusing each trial's draws across amplitudes and offsets isolates the effect of changing the input. Repeated plain-rounding rows have identical values.

At 16 kHz the tone completes exactly 503 cycles in 16,384 samples (491.2109375 Hz). The first nine harmonics are below Nyquist. A rectangular-window real FFT gives one-sided error power per positive-frequency bin as 2 × |FFT(error)/N|². H1 uses the sum over harmonics 2 through 9, then averages the power over trials before taking the dB ratio. Every finite-record bin includes broadband noise. This metric measures power in the specified bins, including accidental noise in them. It does not estimate pure harmonic distortion or perceived noisiness.

## Measurements

| At 2.25 LSB | Total error power (LSB²) | Harmonics 2–9 power (LSB²) | Reduction vs plain |
|---|---:|---:|---:|
| Plain | 0.06647 | 0.015212 | — |
| TPDF | 0.24971 | 0.000236 | 18.10 dB |
| Subtractive | 0.08322 | 0.000074 | 23.15 dB |

**H1 was refuted for this finite-record test.** Plain rounding had the lowest mean square error here. Its errors concentrated in harmonics that follow the input, while dither spread more energy into other bins. At 0.25 LSB peak, all plain output codes were zero. Its 0.03125 LSB² of error was entirely at the fundamental. A harmonics-only metric would miss that failure.

**H2 was supported within the tested conditions.** With 196,608 samples at each DC level, the largest absolute conditional means for TPDF and subtractive dither were 0.00138 and 0.00186 LSB (limit 0.01). The largest variance discrepancies from 1/4 and 1/12 were 0.00102 and 0.000304 LSB² (limit 0.005). The maximum subtractive empirical-CDF distance from a uniform law was 0.00309 (limit 0.01). Passing a finite grid measures agreement with theory on these inputs.

At x = 0 the TPDF error fell within 0.25 LSB of zero with probability 0.74956. At x = 0.5 that probability was exactly zero. At the half step the integer decoder can return only half-integer errors. Equal means and variances can conceal different distributions.

At the 130 LSB overload control, about 11% of samples saturated for each dither. TPDF and subtractive error variances rose to 0.66308 and 0.52683 LSB² respectively. Neither interior-cell prediction applies at a clipped rail. All four amplitudes, including the 32.25 LSB control, remain in the trial file.

## Sources and scope

- Lipshitz, Wannamaker and Vanderkooy (1992) describe all three encoder/decoder arrangements. We inspected the article and applied its signed error model and no-overload condition to a finite-range PCM implementation. [Quantization and Dither: A Theoretical Survey](https://aes.org/publications/elibrary/elibrary-page/?id=7047)
- Wannamaker et al. (2000) derive the constant first two moments and the total variance of nonsubtractive TPDF. We inspected Theorems 5–6 in the authors' manuscript and compared those predictions against per-offset measurements. [A Theory of Nonsubtractive Dither](https://www.robertwannamaker.com/writings/ieee.pdf)
- Analog Devices (2002) explain integer-cycle FFT testing. We read the application note and adopted its coherent-sampling criterion. Actual converter clocks, analog noise, anti-alias filters and nonlinearity are outside this simulation. [Coherent Sampling vs. Window Sampling](https://www.analog.com/en/resources/technical-articles/coherent-sampling-vs-window-sampling.html)

These are simulations and analytic checks. We use pseudorandom sequences in finite records, one tone frequency and a small DC grid without noise shaping. No recording, hardware converter or listener was evaluated. Subtractive reconstruction needs a synchronized stream and retains fractional outputs. A standalone signed 8-bit PCM file contains only the integer encoder codes.

## Development evidence

V0 tested the most fragile distinction, equal moments versus input-dependent TPDF error distributions. A two-offset independent [probe](evidence/probe.py) returned 0.74182 and 0 for the central-error probabilities, with the [raw output](evidence/probe.txt) preserved. V1 added finite signed rails, shared-stream quantizers, the full sine/DC protocol, CSV regeneration and a four-way playback demo. The raw results above capture the failed joint H1 target and the overload counterexample. V1 source SHA-256 is `e8367eb912ccffea1fbb71e4befb4bcac1d3d4a317ecf96b03232c6b7df265e7`.
