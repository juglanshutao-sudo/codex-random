# Why a minimum is certified

## The prime boundary

A cube has one 0, 1 or - in each variable position. An eligible cube covers at least one ON row and no OFF row. Dropping a literal can only enlarge coverage. Once an expansion reaches an OFF row, further expansions cannot repair it. Hence an eligible cube is prime precisely when none of its one-step expansions is eligible. Replacing a nonprime by an eligible expansion removes a strictly positive literal cost. If the enlarged term duplicates another, removing the duplicate saves another positive term cost. A term covering no ON row can be discarded. It follows that every optimal cover consists of distinct eligible primes.

The producer starts with all ON and DC minterms, merges adjacent terms with equal care masks, and retains unmerged terms. Each legal cube is reachable from its two legal halves, so this generates all maximal legal cubes. It discards those covering only DC. The checker instead scans every ternary string and all assignments and tests every single deletion of a literal. It compares its entire reconstructed chart with the submitted chart, including costs and ON intersections.

## The state table

The chart is ordered lexicographically by cube, with '-' before '0' before '1'. A state [i, m, c, k] describes a suffix starting at chart index i. Bit r of m denotes the actual ON minterm r still needed. c is the optimum completion cost and k is its multiplicity. The root uses index zero and all ON minterms. The checker receives the original problem independently. It demands that the proof embed its exact normalized form and that the submitted table contain precisely the reachable states.

1. With an empty need, the unique cheapest completion is the empty subset, with cost zero.
2. If the union of the remaining chart rows misses any required minterm, the state has price null and count zero.
3. The skip branch advances the index. The take branch also removes covered rows and adds the current price. Taking a positive-cost row that covers nothing new can never be optimal.
4. Choose the least feasible branch cost and sum counts among branches attaining it. The two branches use disjoint sets of subsets. Since all children increase the chart index, induction proves both claims at every state.

The selected witness arrays must be distinct prime subsets of the claimed price. A second direct check substitutes every input assignment into each witness and tests the ON/OFF requirements. DC values are not constrained.

## Read a small root by hand

The bridge chart is [-0, 0-]. Its root has i=0 and m=1 (only row zero). Skipping -0 allows exactly one completion at cost 2, namely 0-. Taking -0 leaves no unfinished row and costs 2. The certified root is [0,1,2,2]. In the repriced example, the skip branch now costs 4. The take branch still costs 2, so multiplicity drops to one. The certificate is an exact exponential-size dynamic-programming transcript in the worst case. Correctness depends on the bounded checker and the positive-cost model.

## Files

- solver.py uses bitwise prime merging and an ordered suffix decision recurrence.
- checker.py imports no solver code. It rebuilds the chart by exhaustively checking ternary patterns and replays proof equations using sets of row indices.
- problem.py holds shared schema validation, JSON handling and display notation.
- verify.py supplies a third cost/count oracle. It visits all legal cubes, including nonprimes, and prices forward unions of covered rows, without generating a prime list or consuming the proof.

## Count the covers that use a given prime

A printed witness shows one path in the ordered state table. To measure participation across all covers, first verify the certificate, then traverse all transitions that preserve the certified optimum. The root has one optimal prefix. At each chart index, aggregate the number of optimal prefixes arriving at each remaining-row mask. Propagate that number along every optimum take or skip edge. For every optimum take edge, add the prefix count times the target state's certified completion count to this prime's frequency. A completed state has exactly one empty suffix. No higher-index prime occurs after completion.

Every optimal cover using the current prime crosses exactly one such take edge. Prefixes encode different choices of lower-index primes, and suffixes encode different choices of higher-index primes, so their product counts the distinct subsets through that edge without duplication. Merged states can have multiple prefixes. Weighting only by suffix count would lose them. This pass performs at most two transitions per visited state and does not enumerate complete covers. The prime chart separately supplies the list of ON minterms that have exactly one covering prime. The stored certificate fields and version stay the same.
