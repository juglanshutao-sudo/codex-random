# WindowBench development evidence

## V0 · Coherent amplitude calibration

- Objective: isolate finite-record scalloping and catch an incorrect amplitude normalization before comparing window families.
- Implemented: deterministic complex-tone generator, three periodic tapers, normalized FFT, 33 fractional-bin offsets and a denser-grid control. The calibrate command remains separately runnable.
- Observed: the native-grid half-bin error was −3.922343037 dB for rectangular, −1.423622806 dB for Hann and −0.009777924 dB for flat-top. Rectangular agreed with the exact finite-N expression 1/[N sin(π/(2N))]. All three on-bin amplitudes equaled one to twelve places. Three spike tests passed.
- Open issue at V0: the amplitude result provided no evidence about resolving multiple components.

## V1 · Matched two-tone study

- Objective: test whether amplitude flatness impairs separation, and find a regime where a narrow main lobe alone is insufficient.
- Implemented: paired frequency/phase matrix, strict peak-location and amplitude gates, valley-depth readout, matched strong-only controls, sensitivity to the trough cutoff and 16×/64× grid, auditable raw records, a parameterized example with complex waveform and spectra, and a data-generated figure.
- Observed: 1,944 paired readings, 243 unique matched control readings and 243 group summaries. Under the primary definition equal-level components two bins apart passed 24/24, 15/24 and 0/24 times for rectangular, Hann and flat-top respectively. For a −30 dB component at four bins the counts changed to 0/24, 24/24 and 0/24. Substituting the denser frequency grid changed 0/648 inspected calls. With a 6 dB trough requirement, the Hann 2-bin equal-level count fell from 15 to 9. These are fractions of a deterministic grid.
- Verification: seven unit tests cover calibration, the Dirichlet oracle, FFT samples against direct DFT, grid interpolation, a sidelobe impostor, a merged peak and separated peaks. CSV reproduction and figure commands are in the README.
- Open issue: all paired frequency offsets translate the same dense grid and all records are complex analytic tones. A useful extension is a seeded complex-noise challenge with matched noisy nulls, coupled with offsets between dense-grid points to test phase-grid sensitivity.
