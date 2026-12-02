# P16 final independent recheck

**Decision: accept revision `728b69d60db18598452c76cf28b6c63f5f4e0875`.** The independent V1 reviewer (P07 owner) retested the frozen Git tree on 2026-12-02. The original bound-explanation and complexity findings are closed.

## Clean reproduction

```sh
work=$(mktemp -d)
git archive 728b69d60db18598452c76cf28b6c63f5f4e0875 timewitness--13021313--p16 | tar -xf - -C "$work"
cd "$work/timewitness--13021313--p16"
python3 -B -m unittest discover -s tests -v
sh demo.sh
python3 -B timewitness.py explain examples/parallel.json proof min
python3 -B timewitness.py explain examples/parallel.json archive max
```

All 11 tests passed, including the project's exhaustive check (137 feasible, 23 infeasible). The demo independently regenerated the release input and verified its 91-day span, the press schedule, a disconnected negative cycle of sum −1, and five endpoint proofs.

## Independent numerical and certificate checks

I re-ran the V1 dense Floyd–Warshall oracle against the **new** solver on the original 350 seeded networks, with random origins, parallel edges, isolated events, self loops and signed integer bounds up to 80-digit multipliers. All 94 feasible windows and 256 infeasible classifications agreed across every event. For the 256 conflicts, asking for an endpoint returned the global contradiction. The 701-event large-integer chain still produced exactly [699×10^60, 699×(10^60+1)] at the terminal event and unbounded on both sides for its isolated event.

For each event and side of every feasible network, I called the new `explain` and replayed the answer. For 267 finite endpoints, I reconstructed each signed weight from the named original rule, checked consecutive vertices and orientation, added the weights, matched the oracle and verified the attaining schedule against every original inequality. For 789 unbounded endpoints I moved all times outside the reported cut by +10^90 or −10^90, according to direction. Every shifted schedule still met every original constraint and fixed the origin at zero. Six earlier CLI corruptions covering windows, schedules and cycles continued to exit 2.

**Independent parallel-rule fixture.** My temporary network used events gate (origin), dock, lift and free. Gate→dock had parallel intervals [−9,13] (`wide`) and [2,5] (`tight`); lift→dock had interval [4,9] (`load`). For each of the five rows below I ran `python3 -B timewitness.py explain NETWORK EVENT SIDE > proof.json`, then `python3 -B timewitness.py verify NETWORK proof.json`. All five verified.

| Query | Returned proof |
|---|---|
| lift min | load.max +9, tight.min −2; sum +7 in the reverse direction gives −7 |
| lift max | tight.max +5, load.min −4; sum +1 gives +1 |
| gate min | Empty path with sum and value zero |
| free max | Null; cut contains dock, gate and lift |
| free min | Null; cut contains dock, gate and lift |

Replacing the finite witness's target time by the other extreme, changing the empty-path sum to a Boolean and replacing either cut by [gate] each caused verification to exit 2. The two directions now expose an exact explanation a coordinator can use to identify which rule to negotiate. The attaining schedule distinguishes a tight endpoint from a merely implied loose limit.

**Complexity and limits.** I checked `arcs_for`, the relaxation loop and lazy-heap searches. The revised O(VE + (V+E) log(2+E)) unit-cost bound for constructing and solving includes sorting labelled parallel edges and heap growth. O(V+E) storage matches the adjacency, arc and heap representation. Rechecking a single endpoint proof scans rows, events and its supplied steps. These bounds assume ordinary hash-table operations and unit-cost integers. The verifier also needs time proportional to actual serialized input and integer bit lengths in practice. This recheck concerns integer difference constraints, including release-date reconstruction. It did not test resource allocation, working-day calendars or adoption by a release coordinator.

## Oracle reproduction details

Seed Python's Random with 7193. For each of 350 networks choose n with randrange(1,13), order vertices v0…v(n−1), and choose row count with randrange(0,2n+1). Draw endpoints with choices(vertices,k=2). Draw initial lower and upper bounds with randint(−9,8), randint(−8,9), multiplying both by 10^80 for row indices divisible by 19. Omit lower bounds when index modulo 3 is 1 and upper bounds when it is 2. Choose the origin with choice(vertices) after all rows. Initialize the distance diagonal to zero, keep the minimum parallel weight per direction and compute ordinary all-pairs closure with exact integers and absent edges as infinity. A negative diagonal means infeasible. Otherwise the origin row gives the upper windows and the negated origin column gives the lower windows.
