# P04 independent prior-work and hypothesis review

Reviewer /root/p12, author /root/p04, frozen project 4941a230143e32ddcd4316ed6702da0417ae6750, CPython 3.12.14 Linux. Read the frozen protocol and README, opened the cited sources and ran the frozen V0 and a custom case.

Camarri–Pitman give exact and asymptotic laws for unequal probabilities. In §3.1, equation (17) specialized to the first repeat gives the symmetric-polynomial survival calculation, with their zero-based draw index taken into account. The deliverable's contribution is a reproducible finite-case comparison with integer arithmetic. [Camarri and Pitman](https://www.maths.tcd.ie/EMIS/journals/EJP-ECP/article/download/58/58-115-1-PB.pdf)

The Toronto note explicitly conditions the Poisson-pair approximation on moderate n and a distribution that is not overly concentrated. The 30% hotspot is a legitimate stress case and its failure is expected from that discussion. The direction and size of the error for the specified case add teaching value. The official R interface uses equiprobable labels and permits k-way coincidences. Its median 23 agrees with the frozen control. [Toronto lecture note pp. 3–4](https://www.utstat.toronto.edu/keith/papers/birthdayproblem.pdf) · [R stats manual](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/birthday.html)

H1 and H2 have a specified finite draw range and a single actionable absolute-error bound. H3 is universal and therefore falsifiable by the exact pair. `python3 -B v0.py` printed 16/27 at n=2 for both and 32/243 vs 40/243 at n=3. `python3 -B collision.py case --weights 4,4,1 --draws 3 --trials 100 --seed 73 --fractions` independently exercised the CLI result 32/243. No new probability law is claimed. H1 supported within range, H2 and H3 refuted.

P04-L12-1 (minor, explanatory) — To make the mechanism of the matched-moment counterexample reproducible on paper, derive S(3)=1−3q₂+2q₃ by inclusion–exclusion. This connects the empirical comparison to the exact role of triple matches. It also explains how to choose a discriminating pair without interpreting the canned examples as a novel theorem. The testing conclusions stand.
