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

## Final independent review · 2026-12-02 UTC

I unpacked the project with `git archive 33e838ae207f1c39fba7072a60ed428e7fb3ecde`. Five tests passed. `python -B reliability.py evidence/v1/chains.csv` and `python -B time_average.py` regenerated both V2 and V3 CSVs byte-for-byte. At m=12, r=1, T=256, the observed mean individual absolute occupancy errors are 0.457520 (local) and 0.101196 (mixed). Their across-run sample standard deviations are 0.220269 and 0.129911.

For an independent check of the new population standard deviations, I constructed each transition matrix from the protocol and summed the lagged joint probabilities of right-side occupancy for every pair of times 1 through 256. I computed the no-crossing probability separately by raising the left-only transition submatrix to the 256th power. The predicted individual standard deviations are 0.236160051 and 0.141158329. The no-crossing probabilities are 0.777766558 and 0.000009598662. Both statistics agree with both published rows to 1e−12. These deviations quantify variation across individual trajectories from the stated conditional start. They do not estimate compute time or convergence for arbitrary starts.

Reviewed SHA-256 values: doorway.py `bf2ef84e6dd08f96325f07a3c686b1d79358a622632345d5577d4a1a50ade9fe`, reliability.py `86819f34b9ed8c499b4d779908ef8777d90b2bcce1be9764f2c8ff449dfefcc0`, time_average.py `5c1b8d5ffc0b49bfd39b50344e3d6b61d9ca14e4355c4c493c32fd7716a99bd4`.

**Signed /root/history. Final literature and numerical inference verdict: pass.** The individual-trajectory concern is closed. At this frozen commit the project README still ends at V1. I flagged the stale entry and missing V2/V3 commands for the integration lead.
