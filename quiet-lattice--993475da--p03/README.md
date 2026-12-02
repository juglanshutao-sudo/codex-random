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
python diagnostics.py --out reproduced
python -m unittest -v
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

## Why the 20 dB result changes with record length

![Harmonic-bin power shrinks with record length for both dithers. A decoder slip raises error power at fractional DC levels.](evidence/diagnostics.png)

The follow-up fixes the 2.25 LSB tone, phase, sampling rate and harmonics, then increases the record length. It uses 48 fresh PCG64 streams keyed with a separate domain value (3003). Each longer measurement starts with exactly the shorter measurement's samples, including dither. Lengths within a trial are paired. In the figure the dotted curves and black ticks show analytic predictions.

| Samples | Bin width (Hz) | TPDF reduction vs plain (dB) | Subtractive reduction (dB) |
|---:|---:|---:|---:|
| 16,384 | 0.97656 | 17.89 | 22.53 |
| 32,768 | 0.48828 | 21.00 | 25.58 |
| 65,536 | 0.24414 | 23.81 | 28.58 |

Independent, zero-mean sample errors with variance σ² contribute expected power 2σ²/N to each positive, non-Nyquist bin. Eight bins together contribute **16σ²/N**. The original window therefore predicts floors of 0.00024414 LSB² (TPDF) and 0.00008138 LSB² (subtractive), or reductions of 17.95 and 22.72 dB against the plain baseline. Doubling N halves the broadband contribution in these eight bins. It leaves the deterministic lines from plain rounding at 0.0152124 LSB². Both dithers cross 20 dB in the longer follow-up windows. The frozen H1 verdict applies to its original window and trials.

The experiment also preserves the complex coefficients, including phase. Across independent repeats the average real cross-product for **distinct trial pairs** estimates the repeatable component of the bin power. The sum of the unbiased complex sample variances estimates the random contribution. For TPDF and subtractive dither the random-component estimates were within 5% of the analytic floor at every length. The estimated repeatable component ranged from −0.000000638 to +0.000001903 LSB² across the six dither cases. Finite-sample cross-products can be negative, so the CSV retains their sign. [All complex coefficients](evidence/line-coefficients.csv) · [Length and power decomposition](evidence/length-summary.csv)

## A one-sample decoder slip

We kept every encoded integer and changed which draw the decoder subtracted. With a synchronized decoder, the predicted mean squared error is 1/12 LSB² for each input. For an independent or one-sample-delayed draw, the encoder's upper code occurs with probability p, where p is the fractional part of x. Removing an independent, zero-mean uniform draw then gives **p(1−p) + 1/12** LSB² at each unclipped sample. For the sine we average this expression over its samples. A separately generated predecessor supplies the delayed decoder's first draw.

| Input (LSB) | Synchronized | One sample late | Independent replacement | Prediction for either mismatch |
|---|---:|---:|---:|---:|
| DC 0 | 0.08337 | 0.08336 | 0.08326 | 0.08333 |
| DC 0.25 | 0.08338 | 0.27080 | 0.27095 | 0.27083 |
| DC 0.5 | 0.08329 | 0.33313 | 0.33322 | 0.33333 |
| Sine, 2.25 peak | 0.08341 | 0.23792 | 0.23823 | 0.23777 |

Units are LSB². A zero-input power check misses this synchronization fault because the stored integer is always zero. A half-LSB DC input exposes a fourfold increase. This comparison addresses per-sample error power. Temporal correlations can differ between the two mismatch mechanisms. [Per-trial measurements](evidence/sync-trials.csv) · [Sync summary](evidence/sync-summary.csv)

To regenerate the figure from either evidence directory, install optional Matplotlib 3.10.8 and run `python plot_diagnostics.py reproduced reproduced/diagnostics.png`. NumPy alone reproduces every numerical result and the audio demo.

## Sources and scope

- Lipshitz, Wannamaker and Vanderkooy (1992) describe all three encoder/decoder arrangements. We inspected the article and applied its signed error model and no-overload condition to a finite-range PCM implementation. [Quantization and Dither: A Theoretical Survey](https://aes.org/publications/elibrary/elibrary-page/?id=7047)
- Wannamaker et al. (2000) derive the constant first two moments and the total variance of nonsubtractive TPDF. We inspected Theorems 5–6 in the authors' manuscript and compared those predictions against per-offset measurements. [A Theory of Nonsubtractive Dither](https://www.robertwannamaker.com/writings/ieee.pdf)
- Analog Devices (2002) explain integer-cycle FFT testing. We read the application note and adopted its coherent-sampling criterion. Actual converter clocks, analog noise, anti-alias filters and nonlinearity are outside this simulation. [Coherent Sampling vs. Window Sampling](https://www.analog.com/en/resources/technical-articles/coherent-sampling-vs-window-sampling.html)

These are simulations and analytic checks. We use pseudorandom sequences in finite records, one tone frequency and a small DC grid without noise shaping. No recording, hardware converter or listener was evaluated. Subtractive reconstruction needs a synchronized stream and retains fractional outputs. A standalone signed 8-bit PCM file contains only the integer encoder codes.

## Development evidence

V0 tested the most fragile distinction, equal moments versus input-dependent TPDF error distributions. A two-offset independent [probe](evidence/probe.py) returned 0.74182 and 0 for the central-error probabilities, with the [raw output](evidence/probe.txt) preserved. V1 added finite signed rails, shared-stream quantizers, the full sine/DC protocol, CSV regeneration and a four-way playback demo. The raw results above capture the failed joint H1 target and the overload counterexample. V1 source SHA-256 is `e8367eb912ccffea1fbb71e4befb4bcac1d3d4a317ecf96b03232c6b7df265e7`.


V2 addressed the independent method review's binary64 half-step counterexample. The lower neighbor of 0.5 LSB, 0.49999999999999994, now encodes as 0. Exact ties encode upward. The new test covers both immediate neighbors of six boundaries, all three modes and the clipped rails. Replaying the main experiment and WAV after the fix reproduced all six archived output files byte for byte. [Method review](reviews/methods.md) · [Literature review](reviews/literature.md) · [Reproduction and counterexamples](reviews/replication.md)

V3 investigated the reviewers' record-length and stream-alignment questions with the additional measurements above. The algebra test compares the complex-variance calculation against explicit distinct-trial products. The synchronization test checks a new seed against the integer and half-LSB predictions. All three unit tests passed, and a fresh run reproduced all four follow-up CSV files byte for byte in the tested environment.

## 独立终验与交付

本批验收所用代码为 `17bb76dd1`。各项复核均保留原始发现及修正后的结论。[独立评审](reviews/README.md) · [批次报告](../_lab/batches/20261201-993475da/report.md)
