# Edge Echo · Frozen study protocol

Registered P03 · 20261201-heliograph-4e0021 · owner /root/window · edge-echo--4e0021--p03. Frozen 2026-12-01 before V0 or any numerical experiment. The target is a reusable local command-line experiment for analysts studying short uniformly sampled records.

## Observations and comparators

Use the original mixture x(t)=sin(2π(0.027t+p))+0.30 cos(2π(0.19t+0.5p)) at integer t. The first component has unit amplitude, setting a common error scale. Length N in {32,64,128}, starting phase p in {0,0.25,0.6} cycles. Single-pass low-pass Butterworth order in {2,4}, critical frequency c in {0.06,0.15,0.35} as a fraction of the Nyquist rate. The forward-backward response has squared magnitude.

Five histories share samples exactly on [0,N−1]. Outside this interval either continue the harmonic formula (“harmonic”), hold nearest endpoint (“hold”), repeat the whole crop by even reflection without duplicated boundary samples (“mirror”), hold the nearest endpoint plus one (“upper”), or hold it minus one (“lower”). The last two are deliberate hidden steps at both ends, each one full low-frequency-component amplitude. These illustrative histories have equal design weight and imply no frequency of occurrence in live recordings.

Filter extended histories with a second-order-section forward-backward Butterworth filter, trim back to the observation and compare two contexts of 512 and 1024 samples at each end. Require maximum disagreement ≤10⁻⁹ original amplitude units in every case. Validate the harmonic truth against its analytic attenuation from |H|², also to 10⁻⁹. A failed numerical check invalidates the experiment. Use the longer-context result as the finite reference. Apply four estimators independently to the same bare crop, using the same filter design in transfer-function form: baseline odd padding, even padding, constant padding, and full Gustafsson initial-state optimization. For padding use SciPy's explicit default length 3(order+1); for Gustafsson use irlen=None.

## Measurement and predictions

Report signed errors at each index with distance to left and right edge, paired method/continuation/parameters, worst endpoint error E=max(|error[0]|,|error[N−1]|), and smallest symmetric trim m leaving at least one sample with every retained |error|≤0.01. Empty results carry a missing margin and zero retained samples. A margin is conditional on the history and tolerance. A one-sample left/right crossing cannot certify the rest of the interval.

- **H1** On the 54 harmonic cases, Gustafsson beats odd padding in endpoint error E in at least 60% of cases. Count only strict wins and publish losses and numerical ties (absolute difference ≤10⁻¹² treated as tied). A lower fraction refutes H1.
- **H2** On the 54 mirror cases, even padding gives E at most half the odd baseline E in at least 80% of cases. Include equality without display rounding. A lower fraction refutes H2. The deliberately matched reflection may favor even padding; the long truth repeats reflections beyond the finite padding.
- **H3** On each of the 54 length/phase/filter configurations for the upper/lower pair, at least one endpoint has half-gap |y_upper−y_lower|/2 >0.20, and thus every estimator seeing only the crop has absolute error >0.20 on at least one history at that endpoint. One counterexample refutes the magnitude claim. Also report half-gaps by depth so the lower bound can be inspected.

Publish all 1,080 method/history cases (54 × 5 × 4), references and estimates at all crop samples, hypothesis numerators and denominators, and a replayable indistinguishable-history example. Compare H1 and H2 against the same odd baseline. Thresholds and the panel stay fixed after observing results. Use crop identity checks, long-context convergence, analytic harmonic agreement, and a direct check of the triangle-inequality lower bound against each of the four fitted outputs. This deterministic comparison supports claims about this panel. The lower-bound argument itself applies to any estimator returning one value for the shared observation at that coordinate.

## Source observations and gaps

- Gustafsson derives initial states by minimizing the discrepancy when reversing the order of the two filter passes (section 2). That objective differs from predicting an unseen continuation. We explicitly score long-history discrepancy. [Original manuscript](https://www.diva-portal.org/smash/get/diva2%3A315708/FULLTEXT02#page=2)
- SciPy 1.17.0 documents the default padding length, the three endpoint extensions, full versus truncated Gustafsson filtering, and an example with exact odd continuation. The bench tests matched and misspecified continuations with a common error scale. [SciPy filtfilt manual](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.filtfilt.html)
- The original kinematic endpoint study truncated a measured angular-displacement record at three positions and compared padding during smoothing and differentiation. Here the same observed trajectory has several deliberately distinct, known histories and the output of interest is filtered amplitude. [Endpoint error in smoothing and differentiating raw kinematic data (1996), indexed abstract](https://pubmed.ncbi.nlm.nih.gov/8945665/)

These references were inspected on 2026-12-01. All generated histories, retained slices, and reported arrays arise from the equations above. No external recording is redistributed. Three proposed review roles are independent signal-theory review, research-design/counterexample review, and clean-command reproduction.
