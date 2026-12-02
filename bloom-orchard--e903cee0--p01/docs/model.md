# Finite model

Let a filter consist of B disjoint blocks of b bits. For the flat control B=1 and b=m, the entire bitmap. Each inserted key selects block j with probability p_j, then draws k independent uniform positions with replacement inside that block. Negative queries select block j with probability q_j and use fresh offsets. The main experiment sets q_j=p_j. The planted skew gives the first quarter of blocks three quarters of key traffic.

For a query inside one block, let D be its number of distinct offsets. Its distribution can be obtained without Stirling numbers. Begin with P(D=0)=1. For each additional draw, a state with d distinct offsets retains d with probability d/b, or grows to d+1 with probability (b-d)/b. This explicitly accounts for repeated probes.

For d distinct query bits, choose any i of them. One insertion avoids all i with probability

    a(i,j) = 1 - p_j + p_j (1 - i/b)^k.

Independence of n distinct inserted keys gives a(i,j)^n. Inclusion-exclusion gives the probability that all d bits are occupied:

    F(d,j) = sum over i=0..d of (-1)^i choose(d,i) a(i,j)^n.

Weight F(d,j) by P(D=d) and q_j, summing over d and blocks. This predicts the average over random filter construction and query probes. A second, conditional prediction uses the built bitmap directly. If block j contains o_j set bits, its conditional FPR under independent query offsets is (o_j/b)^k. Summing with q_j weights predicts a single build's FPR. Both share an ideal-hashing assumption. The BLAKE2b experiment measures departures and finite sampling variation.

The naive comparator (1-exp(-kn/m))^k assumes homogeneous global load. Occupancy variation matters because x^k is convex for k>1, and skew can also align frequent queries with crowded blocks. A finite exhaustive enumerator on tiny geometries independently checks the first model.
