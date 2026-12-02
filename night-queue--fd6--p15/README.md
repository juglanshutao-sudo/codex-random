# Night Queue

Night Queue chooses exposures for one instrument from a small manifest of fixed sky positions, priorities and supplied visibility windows. It returns the highest-priority plan, accounts for the time and angular distance of each slew, and tells an observer what priority they would give up by requiring each omitted target.

## Run a night

Use Python 3.10+ with the standard library. Tested on Linux with CPython 3.12.14. Run these commands in this directory.

```sh
python3 night_queue.py --help
python3 night_queue.py plan examples/wrap-night.json --text
python3 night_queue.py plan examples/wrap-night.json -o /tmp/wrap-night.plan.json
python3 night_queue.py check examples/wrap-night.json /tmp/wrap-night.plan.json --oracle
```

The eight synthetic targets compete for 3,000 seconds and 64,000 arcseconds of slew. Alder → Bead → Cairn → Drift → Echo earns 40 priority, finishes at 2,869 s and uses 51,917 arcsec. Requiring Flint yields at best 32 priority via Alder → Flint → Echo → Bead. Polar-control cannot appear in any feasible ordering. See the [timeline](evidence/wrap-night.txt), [JSON witness](evidence/wrap-night.plan.json) and [input manifest](examples/wrap-night.json).

## Supply a manifest

All times are integer seconds relative to the start of the night. Coordinates are degrees in a common fixed celestial frame. RA is in [0,360), Dec in [−90,90]. Positions must already be known in that frame. The model accepts these JSON fields exactly.

| Field | Meaning |
| --- | --- |
| `night_s` | End of the night, 0–604,800 s. |
| `start` | Initial telescope pointing, an object with `ra_deg` and `dec_deg`. |
| `slew_rate_arcsec_s` | Constant positive integer angular slew rate, at most 1,000,000 arcsec/s. |
| `slew_budget_arcsec` | Maximum cumulative charged distance, 0–10,000,000 arcsec. Includes the first leg. |
| `targets` | Array of 0–15 targets. Each can be visited once. |
| `id`, `pointing` | Unique ASCII ID beginning with a letter or digit, up to 64 characters; subsequent characters may include period, underscore and hyphen. Pointing uses the same fields as start. |
| `exposure_s`, `priority` | Required uninterrupted integration, 1–604,800 s. Integer reward, 1–1,000,000. |
| `windows` | Up to 256 input-ordered [open, close] pairs per target. Both boundaries lie inside the night. An empty list disables the target. |

A visit may finish exactly at its window's close. One window must contain the **entire** exposure. Touching, overlapping or repeated intervals retain their original zero-based window indices. If multiple windows permit the same earliest start, the lowest index wins. The telescope may reposition before a window opens and wait at the destination. A same-position leg costs zero. No return to the starting pointing is required.

Each great-circle angle comes from atan2 of the 3D cross-product magnitude and dot product. Round the angle in arcseconds to eight decimal places to stabilize integer boundaries, then charge its ceiling as an integer per leg. Travel seconds are the ceiling of this charge divided by the slew rate. Exact optimization refers to these discrete charges and the supplied windows. Real mounts can have acceleration, settle time, axis limits and meridian flips. Visibility, weather, tracking and observatory control are outside this offline model.

## How to read the result

The objective maximizes summed priority, then minimizes the time the final exposure ends, then total slew, then the lexicographic target-ID sequence. A shorter route can win an objective tie. The baseline in the experiments always selects the feasible target with greatest individual priority, breaking ties by earliest finish, shortest next slew and ID.

The timeline spans the whole night, including positive-duration slews, waits, exposures and final unused time. The manifest digest binds the witness to the canonical JSON serialization of the input. Reordering array entries or changing numeric representations can change the digest. The default checker reconstructs each leg and validates continuity, claimed totals, single-window containment and uniqueness. The optional permutation oracle verifies global optimality and every omission for up to eight targets. Search counters are diagnostics.

An omission's direct leg is a diagnostic from the initial pointing. Its direct window is the first feasible exposure when considering time alone, even if the direct leg exceeds budget. For a feasible omission, `best_with_route` is the best plan under the extra requirement to include it. `priority_cost` is zero when later tie-break criteria decide the outcome. The solver reports global infeasibility only after a completed search.

## Why the search is exact

A label records the visited subset, last pointing, earliest possible finish, accumulated slew and ordered IDs. For a fixed ordering, taking its earliest fitting exposure at each step leaves at least as much time for every suffix as any delayed start. Every feasible ordering is therefore represented by its earliest traversal.

Two labels with the same subset and last pointing offer the same future choices. A label that finishes no later and has strictly lower slew can realize every feasible suffix of the other and wins on finish or slew. At equal slew, discard a no-earlier-finishing label only when its prefix is lexicographically no better. A later wait can erase a strict time advantage and expose that final tie. Grouping labels by subset size lets the search discard completed layers. The best terminal label containing each target gives its forced optimum, since all labels at a key share the same membership. The empty route participates.

Subset search takes exponential time and can retain multiple labels for one key. More than 15 targets is a schema error. Above 500,000 admitted labels the program exits with code 2 without returning a partial plan. Admitted counts include superseded labels. Invalid input, failed verification and unsatisfied file operations also return code 2. A successful plan is checked before replacing an output file atomically.

## Reproduce the checks

```sh
python3 experiments/probe.py
python3 -m unittest discover -s tests -v
python3 experiments/validate.py /tmp/night-queue-results
```

The [protocol](experiments/PROTOCOL.md), [seed-level oracle results](evidence/oracle.csv), [dense scaling rows](evidence/scaling.csv), [regression log](evidence/unit-tests.txt) and [iteration record](ITERATIONS.md) cover the discrete algorithm. The [design charter](DESIGN.md) records the source comparisons and their scope. No observing archive or live telescope was used.

## Sources and license

Las Cumbres Observatory describes real requests with windows, target positions and observability constraints. The manifest adopts the windows-and-targets structure at single-instrument scale. [LCO scheduling](https://lco.global/observatory/scheduling/)

Astroplan's scheduling example accounts for slew and filter transitions and includes priority scheduling. Night Queue charges only angular transitions and evaluates a priority-first heuristic against the optimum. [Astroplan tutorial](https://astroplan.readthedocs.io/en/stable/tutorials/scheduling.html)

OR-Tools demonstrates travel-time matrices, waiting and time-window routing. Here every exposure must fit one interval, targets are optional and a separate angular cap constrains travel. [OR-Tools VRPTW](https://developers.google.com/optimization/routing/vrptw)

The implementation, synthetic examples, tests and generated outputs were created for this project using Python and its standard library. The links above are conceptual references. The project carries the [MIT License](LICENSE).

### How late could this order still be run?

`python3 margin.py examples/wrap-night.json evidence/wrap-night.plan.json` replays the certificate, then schedules its exposures backwards from night end. Each reverse step reserves the slew to the already placed successor and chooses the latest legal start across the target's supplied windows. This answers how much lateness the **same route** can absorb if the rest of the night is rescheduled. Margins cannot be added across targets. Disjoint visibility windows can leave infeasible gaps between the reported earliest and latest times. Alder's latest start is second 156, 26 seconds after its planned start. [All five exposures](evidence/margin.json)
