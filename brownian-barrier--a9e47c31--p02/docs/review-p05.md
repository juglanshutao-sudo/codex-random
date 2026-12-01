# Independent methods review · P05

Reviewer /root/p05. Source snapshot 3fed7bc, V1. No implementation contribution.

The bridge kernel conditions on both endpoints, clips observed crossing paths at probability one and accumulates conditional survival using log1p/expm1. Drift drops out of the conditional bridge probability. Independent streams are pooled at path level. The paired error uses B−D on each original path. The twelve conditions reuse paths, a dependence already declared in the write-up. Rare-barrier results correctly delimit interpretation of empirical standard errors.

An independent NumPy generator with seed 724 supplied 25,000 eight-step paths with drift 0.3, volatility 1.7, horizon 0.7 and barrier 0.6. A direct product of per-interval survival probabilities differed from V1 by at most 4.66e−16. Recomputed paired standard error using np.std(B−D, ddof=1)/sqrt(25000) differed by 1.74e−18.

**R1 · successful invalid numerical output, V1.** Run `python experiment.py --output /tmp/barrier-scale-review --sigma 1e-200 --barriers 1e-200 --grids 1 4 --paths 64 --seeds 41`. At both grids the bridge estimate was NaN, its SE was zero and the CLI succeeded. The same happened with both quantities 1e200. The dimensionless process is identical to using sigma=h=1. At that scale the bridge values were 0.2949296 and 0.2901268. Raw-unit gap products and sigma² overflow or underflow. Owner P02 should work with dimensionless inputs or reject an unrepresentable computation before saving invalid statistics. Independent retest pending.

**R1 retest, closed.** V2 experiment.py SHA-256 56309ccd6dd1db1155f0601e2f5d979b911e0b8ddad579cb05e9995489541694. Independently invoked the CLI at scales 1, 1e−200 and 1e200 with seed 41 and 64 paths. Exit 0 and empty stderr in all three cases. The serialized discrete mean, continuous bridge mean, both uncertainty fields and exact probability matched exactly across scales and both grid lengths.
