# WindowBench preliminary record · 20261201-003cd6c1 · P02

## Scope and alternatives

A record-length rectangular window is a meaningful spectral-analysis baseline with narrow main lobe and high sidelobes. Compare against periodic Hann (more sidelobe suppression) and periodic five-term flat-top (flatter amplitude response). A parametric sine fit is appropriate when the number of sinusoids and model are known. Here the observed profiles and local-peak reader are the subjects. A dense frequency grid controls the frequency spacing used by the reader without changing the underlying samples.

## Predictions and study conditions

Use N=256 complex samples at 256 samples/second, yielding native 1 Hz bins. Complex exponentials remove leakage from negative-frequency mirrors, and amplitude is |DFT|/sum(window). At the native sample bins, estimate isolated unit-tone amplitude at the largest nearby bin. Sweep 33 offsets from 0 through 0.5 including endpoints. Compare with a sixteenfold interpolated grid as an explicit estimator alternative.

For pairs, set the strong tone to 40 + offset, where offset is 0, 0.25 or 0.5. Add a second tone above it with separation in {1, 1.5, 2, 2.5, 3, 4, 5, 6, 8} native bins, relative amplitude in {0, −12, −30} dB and phase in {0, 45, …, 315} degrees. The same signal serves all windows. The prescribed two-peak readout uses dense local maxima within 0.5 native bins of each true frequency, amplitude errors within 3 dB of both true tones and a trough at least 3 dB below the lower peak. Select the peak nearest the known frequency when multiple qualify. Evaluate strong-only control records at the same locations to identify sidelobes that could imitate a second line. Report pass fraction and false-positive fraction distinctly, and a conservative fraction requiring both pair recovery and a negative matched null. Examine 1 dB and 6 dB valley thresholds plus denser-grid agreement on representative boundaries. No noise or stochastic fitting enters the model.

Expect flat-top to reduce isolated off-bin bias and often require greater separation for comparably strong tones. Inspect phase reversals and cases where deep sidelobe suppression helps the weak tone. Save condition-level outcomes, offsets, peak coordinates and null outcomes as plain-text reproducible data. Provide selected raw waveforms and spectra for boundary cases, plus generation logic for the entire input grid.

## Reviewed direct references

1. F. J. Harris, 1978. Defines scalloping loss and tabulates bandwidth, coherent gain and sidelobes as distinct properties influencing harmonic measurements. [IEEE paper](https://doi.org/10.1109/PROC.1978.10837)
2. G. Heinzel, A. Rüdiger and R. Schilling, 2002. Supplies window normalization, extensive response comparisons and original flat-top window designs. [LIGO technical report](https://dcc.ligo.org/LIGO-T1400010/public)
3. D. Donnelly and B. Rust, 2005. Discuss frequency sampling through zero padding and the role of tapered windows for spectral estimates. [NIST publication](https://www.nist.gov/publications/fast-fourier-transform-experimentalists-part-iii-classical-spectral-estimates)
4. The SciPy signal processing project documents its periodic configuration and its five cosine terms for amplitude-flat spectra. [SciPy periodic flat-top window](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.windows.flattop.html)
