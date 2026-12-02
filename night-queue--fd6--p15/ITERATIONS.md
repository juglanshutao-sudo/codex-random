# Iteration record

## V0 · 2026-12-02 UTC

Can a single earliest-arrival label safely represent one subset and last pointing? The [executable probe](experiments/probe.py) places four targets on one great-circle arc with a delayed window at B. The ABC prefix arrives at C at 17 using 9 angular units. BAC arrives at 18 using 7. Extending to D under a cap of 10 rejects ABCD (12) but admits BACD (10). The [captured output](evidence/v0-probe.txt) rejects earliest-only pruning. The probe used scalar positions and did not yet solve arbitrary nights.

## V1 · 2026-12-02 UTC

Implemented a strict JSON contract, spherical per-leg accounting, subset/last-pointing frontiers with lexicographic tie protection, exact best-with-target diagnoses, a continuous timeline and an independent feasibility/ordered-subset auditor. The oracle uses the common quantized distance contract, evaluates every permutation and has no dependency on the optimizer. Independent spherical-inverse tests examine the geometry. A 3,000-second mock queue supplies eight named targets and several competing windows across 0° right ascension.

On CPython 3.12.14 (Linux), the demo delivered five targets with priority 40. Its oracle found 91 feasible ordered subsets out of 109,601. All 14 unit/CLI tests passed. The [preregistered corpus](experiments/PROTOCOL.md) covered 160 seeds, 514,048 ordered subsets and 4,924 feasible ones including the empty plans. Every saved objective, omission and witness agreed with enumeration. Priority-first lost prize on 60 nights and tied on 100; its largest deficit was 22. Thirty-seven nights retained multiple labels at some key. This synthetic sample measures correctness and illustrates heuristic losses under its own distribution.

The dense 8-, 10- and 12-target cases expanded 1,037, 5,151 and 24,679 labels respectively. See the actual wall-clock measurements in [scaling.csv](evidence/scaling.csv). Resource costs remain exponential. Live visibility generation, filter transitions and weather-driven replanning require additional physical inputs and are outside the chosen workflow. At V1 the capacity frontier above 12 dense targets and repeated scanning of long window lists remain opportunities for measurement. Independent review is pending.

Commands, scripts, raw rows and demo paths are linked from the [quick start](README.md).

- V2. Independent review showed that changing an exposure's window index to a duplicate window could pass verification. The batch lead tightened the checker to reconstruct earliest legal start and canonical window index together from the actual arrival. A regression test mutates only a duplicate window identity.
- V3. The backwards scheduling diagnostic exposes per-exposure delay margins for a fixed order. A hand-solved case with disjoint windows checks that the latest start is constrained by the rest of the route. All 16 tests passed. The original eight-target certificate replays with the stricter checker.
