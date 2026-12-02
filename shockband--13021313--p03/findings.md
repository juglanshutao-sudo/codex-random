# Shockband experiment results

One nominal 90% interval is issued per synthetic day. Lower interval score is better. Brackets give 95% Monte Carlo intervals from paired path means.

| Setting | Candidate minus baseline | Coverage difference (pp) | Width difference | Interval score difference |
|---|---|---:|---:|---:|
| Persistent rise (settled) | rolling49 − fixed49 | +47.80 [+47.04, +48.56] | +6.66 [+6.57, +6.76] | -12.43 [-12.77, -12.09] |
| Stable process (all) | rolling19 − fixed199 | -0.15 [-0.44, +0.14] | +0.16 [+0.13, +0.19] | +0.21 [+0.20, +0.22] |
| Return after pulse (early) | rolling49 − fixed49 | +6.19 [+5.61, +6.76] | +1.04 [+0.96, +1.11] | +0.45 [+0.39, +0.51] |
| High-scale weekends (weekends) | calendar49 − rolling49 | +21.88 [+21.51, +22.25] | +3.91 [+3.86, +3.97] | -3.70 [-3.80, -3.59] |
| Stable, same update (all) | rolling19 − rolling199 | -0.06 [-0.22, +0.11] | +0.16 [+0.15, +0.18] | +0.21 [+0.20, +0.22] |

The last row holds the rolling update policy fixed while changing only the amount of history. It is a secondary mechanism check for H3, whose preregistered comparison also changes the update policy. The weekend method is supplied with the true recurring scale multiplier.

Protocol check outcomes (see protocol.md for the exact criteria):

- H1 — supported within the simulation
- H2 — supported within the simulation
- H3 — supported within the simulation
- H4 — supported within the simulation

The stable, weekly and pulse scenarios use matched Gaussian innovations. These simulation error bars describe repeated paths under this design. They do not quantify uncertainty about a real demand system.
