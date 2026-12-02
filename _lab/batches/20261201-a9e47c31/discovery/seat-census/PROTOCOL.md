# Registered experiment · Apportion Grid

Batch 20261201-a9e47c31, P03. Owner is the P03 project agent. Recorded before examining census output, on 2026-12-01 UTC.

## Question and finite population

When the votes stay fixed and one seat is added, which of three methods loses a party a seat? At each size, which breaches lower or upper quota? The contribution is a reproducible finite census with exact smallest certificates and explicit tie handling, for a reader who wants to check the numbers by hand or rerun the experiment. This studies house-size changes and quota at fixed populations. It does not change a vote to test the stability of the last seat.

Use all ordered positive integer vote vectors of length k = 2, 3, 4 and total N at most 22. Labels stay fixed throughout. Include common multiples and all labeled permutations, including cases with equal votes. Give each electoral profile and valid house size one count. Seat counts start at zero, with no threshold or reserved seats. Measure quota at H = 1 through N and house losses at transitions H to H+1 for H = 1 through N−1. Inclusion of all ordered compositions prevents a fixed tie rule from becoming a hidden preference for small or large parties. The resulting frequencies describe these finite cases only.

Compare Hamilton largest remainders (quota baseline), Jefferson highest averages (monotone baseline), and Webster highest averages. Use integer floors and remainders for Hamilton. For Jefferson rank v/(s+1); for Webster rank v/(2s+1). Ties favor the earlier label at every H, including equal remainders at the Hamilton cutoff. Record the first witness by (N,k,H,votes in lexicographic order), separately by method and event type. Count a case once even if multiple parties suffer the same event. Record lower and upper breaches separately. For quota q = H v/N the bounds are floor(q) and ceil(q), inclusive even for integer q.

## Falsifiable expectations and stopping rule

1. At least one Hamilton house loss occurs; there are zero Hamilton quota breaches.
2. Both divisor methods have zero house losses. Jefferson exhibits at least one upper breach and zero lower breaches.
3. Webster has at least one quota breach of either kind and fewer quota-breaching allocation cases than Jefferson on the paired grid. A zero count, tie or reversed ranking falsifies its respective prediction.

The domain stays fixed regardless of findings. Enumerate all cases and list first witnesses or an explicit absence. Independently count expected profile totals with combinations. Recompute small domains with separately written exact rational arithmetic, verify reference examples, enforce seat conservation, and record reproducible output hashes. Any disagreement invalidates the corresponding census pending diagnosis. A V0 probe of a few fixed examples may proceed before registration clearance. No full enumeration before clearance.

## References inspected on 2026-12-01

- The U.S. Census Bureau worked four-state example supplies externally published Hamilton (4,6,2,8), Jefferson (4,6,1,9) and Webster (4,6,2,8) fixture values for (2560,3315,995,5012) at H=20. We use the example as an implementation check. Our model fixes the house size. [Methods of Apportionment](https://www.census.gov/about/history/historical-censuses-and-surveys/census-programs-surveys/decennial-census/methods.html)
- Janson and Linusson, sections 1 and 7 of their paper, distinguish a losing party from a transition in which at least one party loses. This motivates our case counting and guards against comparing finite rational profiles with their limiting law. [The probability of the Alabama paradox](https://arxiv.org/abs/1104.2137)
- The section on divisor methods in *Note on axiomatic properties of apportionment methods for proportional representation systems* specifies the signposts for downward and standard rounding and notes that a divisor rule may admit multiple allocations. We expose which tied allocation our label convention selects. [Article](https://doi.org/10.1007/s10107-022-01835-2)
- Julian D. A. Wiseman's “Breaching quota” table gives specific Webster and Jefferson examples independent of our enumeration. They provide positive controls even if the search finds smaller witnesses. [Apportionment, or How to Round Seat Numbers](https://jdawiseman.com/papers/electsys/apportionment.html)

The algorithms and numerical examples above are credited; program, census and explanatory text are original. Python 3 standard library only. No acquired datasets, live services, specialized hardware or stochastic seeds. Principal risks are a cutoff tie misclassified as unique and denominators mixing H with H→H+1.
