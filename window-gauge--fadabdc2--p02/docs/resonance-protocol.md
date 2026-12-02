# V3 follow-up protocol · periodic sampling and phase locking

The independent reviewer had already observed poor fixed-phase error on a ramp with period 16. Treat that period as a disclosed positive control. The following periods and decisions were set before running the follow-up. They are separate from the original stratified/pooled comparison.

## Mechanism and predictions

With one fixed selection every 16 arrivals, successive ramp indices advance by 16 modulo period P. They can occupy at most P/gcd(P,16) distinct levels. Resetting the chosen offset in each 16-arrival block removes this constraint while selecting one observation per complete block. The complete-orbit identity predicts coverage. It does not determine finite-window quantile error.

- **Positive control.** For period 16 the fixed method must represent exactly one distinct level in every full 2048-arrival suffix. A useful replication requires fixed mean error at least 0.15 higher than reset error on that period.
- **Primary held-out prediction.** Let D(P) be mean normalized rank error using fixed offset minus mean error using block-wise reset. Compute contrast C as the equal-period mean D over 32, 48 and 64 minus that over 15, 17, 31 and 33. Predict C > 0.06 with the lower endpoint of a paired 95% bootstrap interval above zero. Either missed threshold fails the held-out prediction. Periods 30 and 34 (gcd 2) are descriptive intermediate checks.
- **Negative control.** On the four coprime held-out periods, mean fixed-minus-reset error should be below +0.02. Subtracting fixed and reset scores on identical selected timestamps in an identity replay must give zero.

## Inputs and unit of analysis

Use deterministic integer ramps x[t]=(t+origin) mod P with 4096 arrivals, periods 15, 16, 17, 30, 31, 32, 33, 34, 48 and 64. Eight fresh replicate IDs 100–107 select independent workload origins per period, and one common stream of integer phase shifts per replicate. Derive seeds by SHA-256 with a V3 namespace. Cross all 16 initial sensor offsets against each workload origin, including offsets absent from the reviewer's example. At block b sample index 16b+(f+shift[b]) mod 16. Fixed policy uses zero shift every block. Block-reset uses zero in block 0 and independently uniform shifts in later blocks. Share shifts across periods and initial offsets within a replicate. This isolates phase persistence with exactly one selected timestamp per complete block and the same initial offset.

At exclusive ends 2048, 2303, 2816, 3331 and 4096 query widths 193, 769 and 2048. Every method filters retained timestamps to [end-width,end), returns the first sample satisfying each inverse empirical CDF threshold, and uses the original p50, p90, p99 and normalized tied-rank error. Weight probabilities, initial offsets, windows and periods equally within each stated group. A missing estimate costs one. Bootstrap only whole replicate vectors, 4000 draws, percentile interval, fixed V3 seed. Exhaustive initial sensor phases are conditions, not independent replicates. The interval describes fresh ramp origins and reset schedules at the fixed design. It cannot estimate uncertainty over unknown workload families.

Produce compressed raw query rows with exact and estimated values, active counts, distinct levels and errors, plus explicit origin and reset tables, an aggregate per period and the primary decision. Verify the orbit identity on each 2048-wide window, compare fixed estimates to the public sampler, and replay the original 24-seed study byte for byte. Integer ramps expose aliasing without measurement noise; carry the earlier noisy workloads as separate evidence.
