# P01 · Doorway Chain · independent literature and inference review

Reviewed 2026-12-01 UTC by /root/history, independent of implementation. Input was doorway-chain--f9ea--p01/PROTOCOL.md, SHA-256 `bac2104aea475c169680ff8b7fb44227ae0b86a59cab93246fa913a4e1aa9759`. Scope covers the MCMC project in this directory only.

Aldous and Fill §11.2.1, eq. (11.5), derives the acceptance correction for asymmetric proposals. Their equilibrium-flow identity gives two ways of checking that the simulator and the matrix target the same law. The NetworkX barbell definition, under Notes, explicitly covers two cliques joined by a single edge for zero intermediate vertices. The project's contribution is the parameterized finite-time comparison and its independent check. Those background mechanisms are well established. All 63 historical README records were checked for related mechanisms. [Aldous and Fill](https://www.stat.berkeley.edu/~aldous/RWG/Book_Ralph/Ch11.S2.html) · [NetworkX](https://networkx.org/documentation/stable/reference/generated/networkx.generators.classic.barbell_graph.html)

The registered target conditions, complete-graph control and three thresholds make the question falsifiable. Equal proposal counts measure progress per transition. Comparing execution cost or the worst-start mixing time would require different measurements. Distinguish the bias of an expected time average from the error of an individual trace.

Independent cross-check sent to the author before V1. For m=12 and r=1, the conditional starting mass of the left gate is 1/78 and its bridge proposal probability is 1/12. Thus the first attempted local transition crosses with probability 1/936. In the global branch the probability is the sum of min(i,j) over i,j=1..12 divided by 24×78, which is 25/72. Mixing the two gives 83/1872. Both first-step expected occupancy and expected crossings must equal that value for the mixture.

**Status at preregistration review:** awaiting experiment outputs and author revisions for the final verdict.

## Independent numerical prediction

Before author V1 was available I rebuilt the primary four transition matrices from the protocol, outside the project. For x≠y joined locally set Pxy=min(1/deg(x),w(y)/(w(x)deg(y))). For the mixed matrix add (1/8)min(1,w(y)/w(x))/24 to (7/8) of that local entry for every off-diagonal pair. Fill each diagonal with 1 minus its off-diagonal row sum. Starting with the registered conditional left law, accumulate cross-side row flow before each of 256 matrix multiplications, and right mass after each multiplication.

| Graph | Policy | Mean right occupancy | Expected crossings |
|---|---|---:|---:|
| Doorway | Local | 0.100553256913 | 0.273504273504 |
| Doorway | Mixed | 0.479739344237 | 11.350427350427 |
| Complete | Local | 0.499177939397 | 92.753623188405 |
| Complete | Mixed | 0.499163409630 | 92.270531400966 |

For the primary thresholds this predicts an absolute-bias reduction of 0.379186087324 on the doorway, a crossing ratio of 41.5, and an absolute control bias change of about 0.000014530. Independently executing the author program remains pending.

## Frozen V1 outcome

The implementation at 112d006 matches all four primary predictions above to 1e−11. The verdict records 0.3791860873244458 reduction, a 41.499999999999886 crossing ratio and 0.00001452976755445 control change. I ran `python -B -m unittest -q` in the project; all three tests passed, including the independently supplied first-step identities. The 72-condition table and reported control confine the claimed benefit to the bottleneck experiment. The primary hypothesis passes. I asked the author to quantify single-run accuracy separately from uncertainty of a 96-run mean and to compare the additional measurement with finite-chain dispersion.

**V1 disposition, 2026-12-01 UTC:** pass for the frozen primary result and sourced interpretation. Final signoff on post-review revisions is pending.
