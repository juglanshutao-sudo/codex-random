# Why the denominator is minimal

A rational uses its reduced numerator and positive denominator. First check whether the interval is empty (coincident endpoints with either endpoint excluded). Otherwise every integer inside it attains denominator one; the winners are exactly one contiguous range of integers. The representative is the integer closest to zero.

## The noninteger case

With no integer in the interval, all allowed points lie strictly between consecutive integers. Initialize the brackets at the floor of the lower endpoint and that floor plus one. A point excluded by an open endpoint can coincide with a bracket. Write the current two bounds as a/b and c/d in increasing order with positive denominators. They have determinant bc − ad = 1.

Every rational p/q strictly between them has two positive integer coordinates

    u = cq − dp       v = bp − aq.

Expand the determinant to obtain p = ua + vc and q = ub + vd. Thus q ≥ b+d. Equality forces u = v = 1 and gives the unique mediant (a+c)/(b+d). The mediant is reduced because any common divisor divides its cross-determinant with a/b, which is one. If this mediant lies in the requested interval, the endpoint-exclusion checks and these four integers prove global optimality. The argument also covers a closed nonintegral singleton.

## How a jump works

Suppose the mediant falls below the interval, counting an excluded lower endpoint as below. Raise a/b along the sequence (a+kc)/(b+kd). For the low endpoint N/D, define G = Nb − Da and S = Dc − Nd. Here S > 0 because the upper bracket strictly exceeds every allowed point. To leave the bracket outside the interval, kS ≤ G holds for an excluded low endpoint, or kS ≤ G−1 for an included one. Take the integer quotient. A failing mediant implies k ≥ 1. Lowering the upper bracket uses G = Dc − Nd and S = Nb − Da with N/D now the high endpoint. Both updates preserve determinant one. The result exposes these quotient runs in traversal order; each run replaces exactly k single mediant advances.

After a maximal run the next candidate is inside or requires a move of the other bracket. The sum of the two bracket denominators increases strictly each time. A fixed allowed rational of finite denominator Q bounds this sum by Q throughout a search, proving termination. For example the mediant of the two distinct endpoint fractions is always strictly interior and supplies such a Q. Across alternating runs the bracket denominators grow at least as fast as Fibonacci numbers, so the number of runs is O(log Q). Each run uses a constant number of big-integer operations, whose cost depends on operand length. The saved trace uses O(number of runs) entries.

## Independent audit

The checker receives the intended interval separately. It recomputes the determinant, tests containment against the actual open/closed endpoints, checks that the candidate exactly attains the bound, then checks each recorded run by taking its claimed jump and testing the next mediant. Monotonicity proves that every intermediate skipped step is outside on the same side. Equality of the reconstructed final bounds binds the trace to the witness. The proof does not depend on trusting the solver's division formula.

For integer certificates the checker verifies the full integer range by inspecting its two adjacent excluded integers. Empty certificates bind to a coincident excluded endpoint. The denominator-scan oracle in verify.py uses numerical membership comparisons and enumerates every numerator at each small denominator. For distinct rational endpoints its finite cutoff follows from their mediant. For a singleton its own denominator suffices.

## Second distinct denominator

For a positive-width interval I with one minimum-denominator witness w, remove w and intersect I with the two open half-lines on either side of w. This partitions every remaining rational between a left interval and a right interval. The original outer endpoints retain their inclusion flags. When w is an included endpoint, one piece is empty. At least one piece contains infinitely many rationals. Neither piece contains an integer: any such integer would itself have been a first-layer winner.

Each nonempty piece has a unique minimum by the determinant argument. Its proof supplies a lower bound on the denominator of every fraction in that piece. Taking the smaller denominator over the two proofs, and retaining both candidates in a tie, therefore gives the entire second layer. Distinct denominators are essential here; in (0,1), 1/3 and 2/3 occupy the same second layer. Verifying the embedded first-layer and branch certificates uses the exact split intervals rebuilt from the caller's endpoints.

Multiple first-layer winners must be consecutive integers. This guarantees at least one half-integer and proves the next denominator is two. All reduced values at that denominator are odd numerators over two. The certificate stores their range in steps of two, and checking the adjacent omitted odd numbers proves the endpoints and completeness. Its cost is independent of the number of tied integers. Empty intervals and singletons exhaust their possible layers immediately.

The producer performs at most three accelerated searches, each starting from the integer brackets. The proof can repeat their shared prefixes. This gives each branch a complete self-contained verification path; the number of jumps remains logarithmic in the corresponding branch denominator.
