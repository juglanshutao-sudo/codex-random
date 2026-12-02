# Calculation and audit trail

For a chosen truth p the probability of a sample with x successes is w(x) = choose(n,x) p^x (1−p)^(n−x). The unconditional coverage is the sum of w(x) times the conditional chance of covering p. The mean interval width uses exactly those same weights. The probability on the horizontal axis is the generating parameter, held fixed.

In a dataset with x successes, each of n draws with replacement succeeds with probability x/n. The conditional count K consequently has distribution Binomial(n,x/n). Its two inverse-CDF quantiles, divided by n, give the ideal interval. All conditional probabilities used to locate these quantiles have a common integer denominator, so equality at a jump uses an exact integer comparison. For 0<p<1 the all-zero and all-one samples always miss, yielding the upper bound 1−(1−p)^n−p^n. At the endpoints the corresponding degenerate interval covers.

For B independent conditional resamples, let r and s be the lower and upper one-based ranks, L and U their count order statistics, and F(k)=P(K≤k). The event that the r-th value is at most k is equivalent to at least r successes in B Bernoulli draws of probability F(k). This gives both tails from the regularized incomplete beta function. Because U<p implies L≤p (when expressed in proportion units), the finite-B conditional coverage is

    P(L ≤ floor(n p)) − P(U ≤ ceil(n p)−1).

The mean count width is the sum over k=0,…,n−1 of P(L≤k)−P(U≤k). Divide by n to express width in proportion units. Complementary tails reduce subtraction of numbers close to one. The simulation independently samples conditional ranks using Python's integer RNG. Its exactly weighted coverage in each replicate has no outer Monte Carlo error. The standard deviation of replicate coverages divided by the square root of the number of replicates estimates the Monte Carlo standard error of the reported mean.

Binomial weights and conditional quantile ranks are formed with integers. Reported probabilities, Wilson endpoints, and special functions use double precision. Very small masses can round to zero. The term “enumerated” describes the finite distribution rather than an unconditional coverage guarantee. Seed replay is checked within the documented software environment.

The Wilson inclusion flag uses the score inequality (x−np)² ≤ z²np(1−p), retaining rational p and the binary value of the computed normal quantile. This distinguishes parameters on opposite sides of a bound even when their floating displays coincide. CSV Wilson endpoint columns report approximate decimal values. Bootstrap inclusion uses integer endpoints and rational n p.
