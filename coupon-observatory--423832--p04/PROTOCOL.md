# Held-out experiment

The pilot used 18 samples per family, K=30, n=20, seed 723 and integer weights. Its mean absolute errors for the singleton and support-uniform estimates were 0.1324 and 0.0000 for uniform weights, and 0.0891 and 0.4640 for weights (50,1,...,1).

Before producing the following study, we chose finite support K=64, IID sampling with replacement, fixed n in {1,8,32,128,512}, and three probability tables. Uniform assigns equal probabilities, head80 assigns 0.8 to symbol 0 and spreads 0.2 equally, and zipf11 assigns mass proportional to rank raised to -1.1. Generate 512 independent training samples per cell using master seed 423832. Compare all estimators on the same realized samples. Each table and sample size gets a fresh random stream per replicate. Use squared error against exact conditional probability as the primary loss. Inspect bias and absolute error as descriptive summaries.

* H1. The known-support uniform estimate has zero squared error in every uniform cell (up to floating point tolerance 1e-15 in estimated mass).
* H2. In head80 at n=32 the singleton estimate has smaller mean squared error than both baselines.
* H3. In head80 at n=1 the empirical zero has smaller mean squared error than the singleton estimate.

For H2 and H3 report paired differences in squared loss and pointwise normal-approximation Monte Carlo intervals. Positive differences mean the singleton method has larger loss. Compare the Monte Carlo means with finite-population occupancy calculations. These comparisons concern repeated training samples from the stated tables. They do not supply individual prediction limits.
