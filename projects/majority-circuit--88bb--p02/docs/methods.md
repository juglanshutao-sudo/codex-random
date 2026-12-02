# Counting three-candidate majority cycles

## Select a probability space

The six bins are ABC, ACB, BAC, BCA, CAB, CBA. Choosing the five positions of separators in a row of n stars and five bars is a bijection onto six-bin nonnegative histograms with sum n. Enumeration therefore covers exactly C(n+5,5) anonymous profiles. An IC sequence can be collapsed to its histogram without changing pairwise preferences. The number of labelled sequences giving histogram h is w(h) = n! / ∏ hᵢ!, so summing that integer weight over an event recovers its IC mass. IAC gives each histogram weight one. In every run the three disjoint events must sum to 6ⁿ or C(n+5,5), respectively.

The A-over-B support is h₀+h₁+h₄, B-over-C support is h₀+h₂+h₃, and C-over-A support is h₃+h₄+h₅. Each margin is twice support minus n. Three strictly positive or three strictly negative margins constitute a directed cycle. A candidate with two outgoing wins is a strict winner. The remaining profiles necessarily include a tied comparison. A tie between the other two candidates can coexist with a strict winner, so classifying every profile with a zero edge as unresolved would overcount.

The distinction between IC and IAC is measurable directly. For a nonempty event E under the uniform histogram measure,

    P_IC(E) / P_IAC(E) = mean(w | E) / mean(w).

At three voters, each cyclic histogram has six labelled arrangements. All histograms average 216/56 = 27/7 arrangements. Their ratio is 14/9. At six voters the two cyclic histograms have 90 arrangements each, below the overall mean of 46,656/462 = 7,776/77, giving a ratio of 385/432. This identifies the weight change that reverses the comparison. It does not require stochastic inference.

## Simulation and falsification

IC simulation draws each voter's bin independently and uniformly. IAC simulation chooses five unique separator positions uniformly, sorts them and uses the six gaps as the histogram. Each simulation creates a separate pseudorandom stream per row using that row's Python seed. Seeds are reused across conditions, so the reported intervals are marginal within rows. Each Wilson interval uses the two-sided NormalDist 97.5th percentile and the Bernoulli count within that run. The table retains every run specified in the protocol. Coverage on these 18 runs is descriptive.

Unit tests use an independently coded graph oracle that compares candidate positions in every ordered ballot for n up to 5, verifies 9,330 ordered electoral outcomes across these sizes, and also rechecks the total IC masses. The exhaustive and simulation paths share the margin classifier; matching simulated and exact rates alone is therefore a limited check. An independent odd-n IAC formula supplies another check. For n odd, P(cycle) = (n+7)(n−1) / [16(n+2)(n+4)]. Reversing every ballot flips all three signed margins and preserves the strict-cycle indicator on both parities. For two voters split ABC and BAC, neither A nor B beats the other, while each beats C. Reversal yields CBA and CAB, with C beating both rivals. Thus reversing all ballots can change strict-winner existence. Candidate relabelling preserves all event types. Even-n unresolved states are tested with explicit hand-built profiles.

## Reference material and project contribution

1. Gehrlein & Fishburn (1976) studied the probability of the paradox in a classical computable formulation. We checked the publisher's bibliographic summary, drew on its framing, and report a finite replication with inspectable profiles. The behavior demonstrated here is established social-choice theory. [Journal of Economic Theory article](https://www.sciencedirect.com/science/article/abs/pii/0022053176900636)
2. *On the likelihood of single-peaked preferences* gives the published odd-n IAC probability that a Condorcet winner exists, 15(n+3)²/[16(n+2)(n+4)]. We checked the indexed publisher passage and use its complement as an external analytic oracle for odd electorates. The odd-n identity between a strict cycle and absence of a winner has a documented even-n boundary. [Publisher article](https://doi.org/10.1007/s00355-017-1033-0)
3. PrefSampling documents IC draws and uniform anonymous profiles under IAC and implements IAC by an urn model. We read the project's IC/IAC reference. Here IAC uses a direct stars-and-bars draw and is checked against a complete census. PrefSampling supports richer cultures and candidate sets. [PrefSampling reference](https://comsoc-community.github.io/prefsampling/reference/ordinal/impartial.html)
4. *When ties are possible: Weak Condorcet winners and Arrovian rationality* treats the complexity of even electorates. We checked the publisher's indexed abstract, then included an explicit unresolved class in our finite experiment. This implementation only distinguishes those tie states needed for strict winners and strict cycles. [Journal article](https://www.sciencedirect.com/science/article/pii/S016548962300032X)

These sources were consulted on 2026-12-01. All code, generated ballots, tabulations and plots in this directory were created for this project. No third-party datasets, copied source code or external graphics are distributed. Python 3.12.14 and Matplotlib 3.10.8 were used for the recorded runs. Core census and Monte Carlo need only the Python standard library; the optional plot script uses Matplotlib.

## Scope and cost

Three candidates, complete strict individual rankings, equally weighted votes, no abstention. Probability statements are conditional on a model; the two cultures were chosen to expose a weighting difference. No empirical voting data were analyzed. The census costs Θ(C(n+5,5)) histogram iterations with six bins fixed, plus integer arithmetic whose bit costs grow with n. The CLI accepts larger n, with increasing time and intermediate integer sizes. The published sweep ends at 15; the experiments do not establish monotonicity beyond that grid. For large n the historical closed form supplies IAC results for odd electorates without enumeration.
