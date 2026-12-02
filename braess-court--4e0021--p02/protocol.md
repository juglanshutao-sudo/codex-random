# 实验预注册 · 2026-12-01

面向交通与网络科学课程。问题是增加一条可自愿选择的道路，对于给定总需求，会怎样改变均衡与社会最优的平均时间？由 /root/research_science 负责在 braess-court--4e0021--p02 中独立实现。输入为合成网络，车辆被表示为可无限细分的连续流量。输出用于验证静态模型。

## Frozen before V0

- Paired comparison. Hold positive demand, all original edge costs and direction fixed. Add exactly the named shortcut. Compare mean private travel time, aggregate latency and price of anarchy under Wardrop equilibrium and social optimum.
- Base fixture. Each arm of the diamond has one unit-slope edge and one unit constant edge. The directed connector joins the variable first edge to the variable final edge. Hold shortcut slope at zero.
- Sweep. Cross 24 demands from 1/8 through 3 by steps of 1/8 with 13 shortcut intercepts from 0 through 3/2 by steps of 1/8. Preserve all 312 rows in deterministic order. No sampling or random seeds. Tabulate exact fractions and signs.
- H1. At demand 1 and shortcut cost 0, mean equilibrium time rises from 3/2 to 2. System-optimal mean stays at 3/2. Post-installation price of anarchy is 4/3.
- H2. All three signs of paired equilibrium change appear. A high connector cost yields a neutral control and sufficiently low demand with a free connector yields improvement.
- H3. After permitting a new route, optimized aggregate latency never increases. Check all 312 cells and a second parallel-route fixture. An existing feasible flow always remains available.
- H4. On the symmetric diamond the cross-route flow equals clamp(2(1-c)-d, 0, d) at equilibrium and clamp(1-c-d, 0, d) at the system optimum. Derivation uses the two equal outer flows (d-z)/2. Compare against the general solver on every grid cell.
- Refutation criteria. Any nonzero exact discrepancy against H1, H3 or H4, absence of any sign for H2, positive used-route gradient gap, negative unused-route gap or nonzero flow-balance error invalidates the respective result. Do not round before comparison.
- V0 gate. A small exact support-enumeration solver must recover all four published canonical costs and certify unused alternatives. V1 adds a network-file command, grid reproduction, raw rows, readable interpretation and invalid-input tests.
- Scope. One origin–destination pair, finite directed small graphs, separable affine nondecreasing costs, finite positive demand. Benefits do not establish road-design predictions. Remaining uncertainty includes sensitivity to asymmetry of the two arms.

## Sources and comparison

Braess, Nagurney and Wakolbinger explain the original directed-network example and distinguish choice equilibrium from efficient routing. Their original numerical coefficients differ from our normalized fixture. [English translation](https://homepage.rub.de/Dietrich.Braess/Paradox-BNW.pdf)

Roughgarden and Tardos give the normalized unit diamond and the before/after values in Figure 1. It supplies a numerical reference at one parameter setting. Our sweep asks where the effect changes sign. [How Bad Is Selfish Routing?](https://www.cs.yale.edu/homes/lans/readings/routing/roughgarden-selfish-2002.pdf)

Beckmann, McGuire and Winsten treat shortest routes in average cost, nonunique assignments, and aggregate-cost minimization in Chapters 3 and 4. Our small exact solver uses their fixed-demand variational principle and reports one certified route allocation when multiple allocations qualify. [Studies in the Economics of Transportation](https://cowles.yale.edu/sites/default/files/2022-08/specpub-beckmann-mcguire-winsten.pdf)
