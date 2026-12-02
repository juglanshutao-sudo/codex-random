# P01 independent research review · V1

Reviewer `/root/review_literature`, 2026-12-02. No design or implementation role in P01–P04. Reviewed isolated P01 tree from `faabd524622a084894808943a13d246a1e8e0abc`, slot brief, protocol, README, evidence and source. All probes ran with Python 3, standard library, without modifying the frozen tree.

## LIT-01 · A single move can increase pairwise separation and reduce feasible schedules

The two-ban demonstration and the fixed-margin census establish the stated insufficiency hypotheses. The slot also asks which individual constraint moves improve feasibility. V1's census groups by board and margin. Its example with two bans could be read as a rule that increasing the number of nonattacking forbidden pairs helps. For exactly two bans this follows from the second-order term. Higher-order placements can reverse it.

I generated boards by combinations, counted their schedules directly by permutations, and checked all delete-one/add-one neighbors in increasing order of dimension and ban count until finding the following witness. Each slash separates rows. With 4 rows and 6 bans, moving the ban in row 2, column 4 to row 4, column 2 changes `###./#..#/...#/....` into `###./#.../...#/.#..`. The nonattacking two-rook coefficient rises from 9 to 10, while the schedule count falls from 4 to 3. The two coefficients lists are (1,6,9,2,0) and (1,6,10,6,1). The common five-ban board has four feasible schedules. Zero use the former banned cell and one uses the newly banned cell. In general, on the common background, subtracting the two cell-usage counts in that order gives the signed change. This identity also covers cases in which the two cells can occur in the same schedule.

**Requested V2 action.** Include this counterexample or an equivalent one-cell reversal and explain the signed move by usage in the common background. Verify the identity with an independent direct permutation oracle and record the conditions tested. Keep all claims about minimum size limited to the specific search order actually verified.

Reproduction from the reviewed project directory:

```sh
python3 -B - <<'PY'
from itertools import permutations, combinations
from rook import analyze
background = {0,1,2,4,11}
schedules = [{4*i+j for i,j in enumerate(p)} for p in permutations(range(4))]
common = [p for p in schedules if not p & background]
for move, mask in ((7,(7,9,8,0)), (13,(7,1,8,2))):
    bans = background | {move}
    pairs = sum(a//4!=b//4 and a%4!=b%4 for a,b in combinations(bans,2))
    print(pairs, sum(not p & bans for p in schedules), sum(move in p for p in common),
          analyze(mask)["rook_numbers"])
PY
```

Independent source checks on 2026-12-02 confirmed DLMF 26.15.8 and the full alternating sum in the University of Lethbridge notes, page 1. MathWorld's rectangular board expression also matches the protocol’s control. The source results support the algorithm. The one-move witness and signed-change explanation above come from the reviewer’s computation. [DLMF §26.15](https://dlmf.nist.gov/26.15) · [University of Lethbridge](https://www.cs.uleth.ca/~holzmann/notes/rook.pdf) · [MathWorld](https://mathworld.wolfram.com/RookPolynomial.html)
