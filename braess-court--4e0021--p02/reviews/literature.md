# Independent problem and literature review

Reviewer /root/playlist, 2026-12-01. I did not implement this project. Source revision 84a4301acddc0947dd3a1739c2acee1bf60b68c9, braess-court--4e0021--p02, Linux, CPython 3.12.14. I extracted only this tree with `git archive '84a4301acddc0947dd3a1739c2acee1bf60b68c9:braess-court--4e0021--p02'` into /tmp/playlist-review-z2/braess-court--4e0021--p02.

## Question, scope and independent checks

Roughgarden and Tardos study stationary nonatomic routing with fixed demand and total latency. Their example and 4/3 bound for nonnegative affine latencies apply here. Nonnegative edge costs justify using simple alternatives when minimizing path cost. The aggregate optimum can only improve or remain equal because the old flow with zero on the new edge is still feasible. At fixed demand this applies to the mean as well. The grid count has no interpretation as the prevalence of harm on real roads. [How Bad Is Selfish Routing?](https://gtl.csa.iisc.ac.in/files/selfish_routing_jacm.pdf)

I ran these commands in the extracted directory.

```sh
python lab.py compare
python lab.py compare --demand 5/6 --cost 1/4
python lab.py sweep --csv > /tmp/playlist-review-z2/312.csv
cmp evidence/sweep.csv /tmp/playlist-review-z2/312.csv
```

At unit demand the means were 3/2 and 2 at equilibrium, 3/2 both times under social assignment. The second setting was outside the sweep. It had after-opening flows 1/12, 2/3, 1/12, each with actual time 7/4. Its system optimum had zero central flow, average 17/12, giving ratio 21/17. As an independent grid check, I derived post-opening equilibrium time as 2d+c for d≤1−c, 2−c for 1−c<d<2(1−c), and 1+d/2 otherwise, using equal utilized-route times and unused-route inequalities. I applied the three branches with Python fractions to every generated row. All 312 equaled the reported time, all 312 CSV rows reproduced byte for byte, totals were 43 harm, 19 benefit, 250 neutral, and the largest reported price of anarchy was 4/3.

## Two literature improvements

1. Cite the prior analysis of parameter and demand ranges by Pas and Principio. They already derived conditions for harm and its intermediate demand interval on a classical network. The contribution here is the executable rational certificate, comparison to social assignment and reproducible normalized panel. The qualitative demand effect is established in the literature. [Pas and Principio (1997)](https://faculty.econ.ucsb.edu/~tedb/Courses/paradox_1.PDF)
2. Clarify the objective when citing the historical original. Section 3 of the 2005 translation explicitly minimizes the most unfavorable **used-route** time for the single-OD case. The software minimizes total latency. The historical and normalized fixtures both illustrate the equilibrium paradox. The Roughgarden–Tardos total-latency statement directly supports the software objective. [Original translation, pp. 447–448](https://homepage.rub.de/Dietrich.Braess/Paradox-BNW.pdf)

The Cowles monograph is available as a scanned PDF, with no searchable text in the interface I used. I did not independently verify its exact chapter/paragraph attribution. Disposition: mathematical interpretation accepted for the stated model, with the two literature clarifications requested. Rerun the piecewise test if the diamond coefficients change. These observations do not assess all input handling or general-graph degeneracies.
