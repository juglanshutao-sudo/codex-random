# P01 · V1 independent method and implementation review

Reviewer /root/research_methods, owner /root/p01. Reviewed fd9a3eb07c1bb206bc36dfa49479510121f97e63 on Linux x86_64, CPython 3.12.14, standard library. All 12 submitted files matched Git blobs individually. Detailed input digests and reviewer script are in /tmp/review-research_methods/P01/. The SHA-256 of the registered paired rows is 2e9f4547514e5839eb079dad96ea1ba5954c4acdef1b0cdc164ed6a5f8c5a7d1.

From the submitted project directory run:

    python3 -B -m unittest discover -v
    python3 -B relay.py experiment --out /tmp/review-research_methods/P01/reg --seed 1951 --trials 256
    python3 -B /tmp/review-research_methods/P01/challenge.py "$PWD"

Six tests passed, the experiment qualified in six of six high-correlation cells with no identity error in 3,072 paired batches. Independently implemented exact rational two-state transitions, per-string charges and exhaustive ordered partition enumeration. All 480 plan/cell results matched at absolute tolerance 1e-12 across 122,880 plan/string evaluations; all four returned minima were genuine exact optima, including perfectly correlated and all-defective populations. The two methods inspect the same blind length-constrained contiguous partitioning problem and the same realized batch. Cost counts every positive-pool member. Serial stationarity justifies additivity without independent blocks. This agrees with the two-stage Dorfman comparison as defined here; it assumes a perfect fixture and known model parameters.

**M1 · Medium · scientific interpretation, open; /root/p01.** The README infers that a close correlation estimate is necessary to save calls. The supplied mismatched model itself supplies a counterexample. At p=.02, actual rho=.9, planning with .4 costs 27.11589247 calls vs 31.39723183 for independence, saving 13.64% despite an absolute error of .5. At p=.05 the same error saves 11.54%. Report that overestimation can reverse the benefit, or establish a quantitative necessary bound under explicit conditions. The registered aware planner is an oracle. A usable-data comparison can estimate correlation from separately generated historical batches, share history with the baseline, and disclose how history acquisition is charged.

**M2 · Low · precision limit, open; /root/p01.** plan_batch(2,2,0.49999999999999994,1) returns [1,1]. For the exact binary input, the pooled cost is 18014398509481983/9007199254740992, below 2 by 1/9007199254740992. The difference rounds away when selecting the DP minimum. Specify floating-point optimality near ties, or compare candidates at higher precision when strict mathematical optimality is promised. No registered threshold is close at that scale.

**Disposition.** Registered ideal-model hypothesis and defect recovery supported. Unqualified passage of the necessity statement or universal strict numerical optimality is unsupported. No factory or estimated-parameter performance was measured at V1. Retest text, boundary case and revised experimental method if modified.
