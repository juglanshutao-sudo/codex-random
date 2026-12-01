# Hankel Decay implementation plan

Two real damped sinusoids, sampled at 1 kHz for 96 samples, share equal initial amplitudes and have independent phases. Their midpoint is uniform from 165 to 195 Hz. We compare a rank-four SVD matrix pencil to a Hann-windowed, 16× zero-padded periodogram with local peaks and log-parabolic refinement. Both receive the correct count of two modes. The pencil assumes constant exponential decay, while the FFT baseline only estimates frequency.

- V0 uses exact noiseless poles at 7 Hz separation. Both frequency and decay must match to within 0.001 in their respective units.
- V1 runs 32 fixed replicates per cell at separations 5, 9, 15, 26 Hz, slow decay pairs (7, 11) s⁻¹ or fast pairs (22, 33) s⁻¹, and realized SNR 10, 20, or 35 dB. Each signal, perturbation, and phase is shared across estimators. Record per-trial output, aggregate denominators and paired outcomes.
- A trial resolves the pair when both sorted absolute frequency errors are within 2 Hz. Primary contrast pools the two slow-decay cells at 5 and 9 Hz separation and 35 dB with equal weighting. A gain of at least 0.25 over the FFT supports the prespecified claim for this grid. A smaller gain fails the stated threshold. No other cell rescues the primary contrast.
- Record damping MAE and signed worst error separately and identify failed pole estimates. Do not interpret the sweep as a universal resolution bound. Index cells and trials, preserve raw estimates, score a separate rectangular FFT variant as a sensitivity check, and use paired wins and losses to clarify the comparison.
- V2 requires independent problem/prior-art review, independent method review and independent reproduction. V3 will investigate a substantive gap using evidence from V1 and V2.
