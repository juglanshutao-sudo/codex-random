# Impact Almanac · 弹跳球碰撞误差实验

在球落地时逐次精确执行恢复系数，仍可能给整条轨迹凭空增加能量。这个可复现实验逐次对照碰撞时刻、反弹动能和理论静止时刻，区分运动方程、碰撞处理以及到达静止状态的误差。65 组参数包含一个故意对齐网格的弹性对照组。

A fixed time step can put the ball below the floor before restitution is applied. Returning it to the floor retains the speed acquired during this extra fall. With restitution 0.5, all four nonaligned step sizes tested gave too much energy on the first rebound, even though the velocity reset equation held exactly. In the aligned elastic control, both solvers reproduced all eight impacts exactly.

![Left, rebound energies at each impact cross the exact settling time for the projected grid. Right, first-impact timing error can rise at a finer step even as its upper bound falls.](docs/impact-errors.png)

## Run the lab

Use Python 3.10+ from this directory. The simulation, oracle and tests use the standard library. The sweep takes under a second on the research host. Output files with the same names are replaced. Give each calculation its own output directory.

```sh
python3 almanac.py case --height 0.5 --gravity 1 --restitution 0.5 --step 0.06 --out /tmp/impact-example
python3 almanac.py sweep --out /tmp/impact-sweep
python3 -m unittest discover -s tests -v
```

The first command prints both summaries and saves per-impact records. The second regenerates [case summaries](data/cases.csv), [event data](data/events.csv) and [the eight checks](data/checks.json), including the original six scientific criteria. It exits nonzero for a failed check. To regenerate the image with Matplotlib 3.6 or later, run `python3 plot_results.py data docs/impact-errors.png`.

## Read the result

For h=0.5 m and g=1 m/s², the first drop takes 1 s and the release energy is 0.5 J. With e=0.5 the continuum ball settles at 3 s. Each grid run continues through 3.75 s.

| Grid step, s | First delay, s | Excess first-rebound energy / release energy | Rebounds after 3 s |
|---:|---:|---:|---:|
| 0.310 | 0.240 | 13.4400% | 2 |
| 0.130 | 0.040 | 2.0400% | 3 |
| 0.060 | 0.020 | 1.0100% | 5 |
| 0.027 | 0.026 | 1.3169% | 12 |

Reducing the step from 0.060 to 0.027 s increased the first-impact delay. The endpoint phase determines the realized delay within its one-step bound. This follows directly from the regular-grid crossing time ceil(t0/dt)·dt in exact arithmetic for the first impact, provided that collision precedes the final partial step.

Across 64 factorial cases and one control, the largest first-eight normalized timing and energy errors of the event-driven method were 2.79e-15 and 1.12e-16 (upper bounds rounded outward). The largest normalized rest-time discrepancy was 1.43e-14. All 32 partially elastic projected-grid trials rebounded after the physical accumulation time. Across the 65 grid trials, 48 exceeded 1% of release energy in their first-rebound error. The four height/gravity combinations check change of scale. They represent repeated dimensionless configurations.

## How high does the next flight go?

Both commands export [apexes.csv](data/apexes.csv), with one row per recorded impact. After launch at speed v⁺ from floor level, free flight reaches its nominal peak v⁺²/(2g) metres above the floor after v⁺/g seconds. The solver can step over that instant. This height predicts the peak of the continuous flight between updates. A maximum taken only over saved frames can be smaller. The export flags predictions whose peak falls beyond the run horizon.

For the 0.060 s example above, the first projected rebound launches at 0.51 m/s and predicts **0.13005 m**. The continuum reference for rebound n is h·e²ⁿ, giving **0.125 m** for n=1. The signed height error is **+0.00505 m**. The matching localized launch predicts 0.125 m. On the last projected rebound, the predicted peak time lies after the 3.75 s observation horizon.

Join the apex table to the event table by case, method and index. `ordinal_rebound` pairs the nth recorded launch with the nth analytic rebound. `post_rest_chatter` preserves a predicted numerical peak but leaves the reference and error blank after the continuum rest-time margin. A perfectly inelastic contact is labeled `rest_at_impact` and has empty peak fields. A numerically unresolved zero launch likewise has no predicted peak. An analytically summed tail contributes no individual rows. Decimal arithmetic on the exported-speed precision retains tiny nonzero heights even when their kinetic energy underflows binary64. [Extreme-gravity example](data/extreme/apexes.csv)

## Work added by the floor projection

At each hit the ideal kinetic loss is (1−e²)·v_before²/2. If the numerical ball penetrates by d metres, projecting it to the floor adds g·d joules at unit mass. From the previous rebound to the next, exact free flight preserves mechanical energy. The rebound energy change should therefore equal projection work minus restitution loss.

For dt=0.060 s in the table, the first impact added 0.02020 J by moving the ball up, dissipated 0.39015 J through restitution and left 0.13005 J of the original 0.5 J. Over the entire run, projection supplied 0.08179 J, of which 0.02019 J occurred after physical rest. The maximum absolute accounting discrepancy across all 4,136 recorded hits was 1.82e−15 times release energy. At the observation horizon the worst full-run discrepancy was 1.91e−15. The calculation includes remaining kinetic and potential energy and, for analytic tail completion, the last rebound's remaining energy as dissipation. [Budget measurements](data/events.csv) · [V3 analysis](docs/iterations/V3.md)

On a held-out 0.05 s grid, the computed height remained +1.735e−16 m at the exact 1 s contact. The strict downward-crossing test detected impact at 1.05 s. On the 0.1 s grid it detected contact at 1 s. This floating-point phase effect is measurable even when the intended decimal timestep divides the first drop time exactly. [Boundary sensitivity](data/boundary-sensitivity.csv)

## Model and oracle

At mass 1 kg, between hits the height after duration s is y+vs−gs²/2. At contact v⁺=−ev⁻. Let t0=√(2h/g). The nth impact time for 0≤e<1 is t0 times [1+2(e+…+eⁿ⁻¹)], and the rebound energy is gh·e²ⁿ. At e=0 there is only one hit. For 0<e<1 the impact times accumulate at t0(1+e)/(1−e). For e=1 the nth time is (2n−1)t0 and flight continues indefinitely. The [decimal oracle](oracle.py) uses 60-digit arithmetic for these expressions before converting its answers to binary64 for comparison.

The [localized solver](dynamics.py) advances by the positive free-fall time √(2h/g) from rest and 2v⁺/g from each subsequent floor departure and applies the velocity reset. When the next flight falls below 2⁻⁴⁰ t0, it analytically sums the remaining flight times from the current rebound. Its tail start and rest time are separate. State at the prescribed horizon is the static continuation at y=v=0. The projected solver advances exact ballistic flights to fixed step endpoints, clips a downward penetration to zero height and reverses/scales velocity there. It processes at most one impact per grid step. A shortened final step reaches the observation horizon. The projected solver enters rest only on e=0 impacts. It has no velocity threshold that could hide persistent chatter.

## Measurements and scope

- In events.csv each row records the solver's observed impact, its ordinal continuum counterpart, incoming/outgoing speeds, energy and penetration before projection. Time errors are signed and divided by t0. Energy errors are signed and divided by gh. A post-accumulation flag uses a 1e-12 t0 margin around the oracle limit to isolate roundoff.
- In cases.csv, paired is the number of reported events among the first eight before the observation limit. Thus the coarsest row in the table contains four paired hits. Max-eight errors use that available prefix. Hits counts all individually processed events, excluding the infinitely many events represented by a localized tail. Empty rest time means no rest was reached by that solver during the observation. Empty oracle rest time denotes elastic motion.
- The experiment concerns constant gravity, a rigid plane, an instantaneous velocity law and vertical motion from positive height. Compliance, drag, changing restitution, sustained contact dynamics and multibody impacts need other references. A complementarity time-stepper would require its own benchmark. No performance claim is made for external solver packages.

Custom runs require representable binary64 times, energy terms and states, with release energy in the normal binary64 range. A run that exceeds one million fixed steps or 100,000 localized hits reports a diagnostic. The [extreme-gravity reproduction](data/extreme/cases.csv) exercises times of order 1e−156 s.

The [preregistered brief and inspected references](BRIEF.md), [V0 experiment](docs/iterations/V0.md) [V1 evidence](docs/iterations/V1.md), [review corrections](docs/iterations/V2.md) and [energy budget](docs/iterations/V3.md) document the study. Batch 20261201-e903cee0, P02, lead p02.
