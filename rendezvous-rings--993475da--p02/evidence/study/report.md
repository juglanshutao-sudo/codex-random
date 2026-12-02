# Placement experiment

Peak is busiest node divided by mean. Brackets give the full seed range around the median. Movement columns are median fractions of all distinct keys or all request units. The two events start from the same base membership.

## standard

16 nodes · 4,096 keys · 8 hash seeds · key 0 receives 1/2 of requests.

| Method | Uniform peak | Request peak | Mean key CV² | Model E[CV²] | Join keys / requests | Leave keys / requests | Survivor moves¹ |
|---|---:|---:|---:|---:|---:|---:|---:|
| MODULO | 1.094 [1.070, 1.180] | 8.499 [8.453, 8.512] | 0.00302 | 0.00366 | 0.942 / 0.971 | 0.939 / 0.969 | 57,599 |
| HRW | 1.102 [1.090, 1.141] | 8.509 [8.471, 8.533] | 0.00360 | 0.00366 | 0.061 / 0.031 | 0.064 / 0.034 | 0 |
| ring × 1 | 3.105 [2.023, 3.809] | 9.397 [8.899, 9.903] | 0.79941 | 0.88580 | 0.038 / 0.019 | 0.044 / 0.022 | 0 |
| ring × 8 | 1.672 [1.383, 2.004] | 8.508 [8.313, 8.897] | 0.10655 | 0.11991 | 0.067 / 0.034 | 0.079 / 0.039 | 0 |
| ring × 128 | 1.160 [1.113, 1.223] | 8.514 [8.449, 8.567] | 0.00863 | 0.01098 | 0.061 / 0.031 | 0.063 / 0.033 | 0 |

¹ Sum over all seeds and both transitions. Each moved key is counted once per transition if both endpoints belong to the surviving membership.

### Capacity envelope · 3/2 × mean

For each base membership, raise key 0's request share from 1/K to 100%. The interval is closed at both ends. The last column summarizes upper endpoints only among feasible seeds. The observations CSV gives exact fractions for all events.

| Method | Any feasible share | Uniform feasible | Configured share feasible | Maximum share, median [min, max] |
|---|---:|---:|---:|---:|
| MODULO | 8/8 | 8/8 | 0/8 | 3.34% [3.18%, 3.93%] |
| HRW | 8/8 | 8/8 | 0/8 | 3.22% [2.90%, 3.71%] |
| ring × 1 | 0/8 | 0/8 | 0/8 | — |
| ring × 8 | 1/8 | 1/8 | 0/8 | 3.10% [3.10%, 3.10%] |
| ring × 128 | 8/8 | 8/8 | 0/8 | 3.15% [2.47%, 3.98%] |

| Seed | HRW − ring128, uniform peak | HRW − ring128, request peak |
|---:|---:|---:|
| 11 | -0.0742 | +0.0371 |
| 23 | -0.0664 | -0.0410 |
| 37 | -0.0391 | -0.0449 |
| 53 | -0.0820 | +0.0391 |
| 71 | -0.0117 | -0.0352 |
| 89 | -0.0469 | +0.0039 |
| 101 | -0.0664 | +0.0098 |
| 127 | -0.0977 | +0.0000 |

HRW had a strictly lower uniform peak on **8/8** seeds. Changing the unit from keys to requests strictly reversed the ranking on **4/8** seeds. Zero differences are ties.

The preregistered six-win uniform-placement threshold was **met**.

## sparse

16 nodes · 3 keys · 8 hash seeds · key 0 receives 1/2 of requests.

| Method | Uniform peak | Request peak | Mean key CV² | Model E[CV²] | Join keys / requests | Leave keys / requests | Survivor moves¹ |
|---|---:|---:|---:|---:|---:|---:|---:|
| MODULO | 5.333 [5.333, 5.333] | 8.000 [8.000, 8.000] | 4.33333 | 5.00000 | 1.000 / 1.000 | 1.000 / 1.000 | 42 |
| HRW | 5.333 [5.333, 10.667] | 8.000 [8.000, 8.000] | 4.77778 | 5.00000 | 0.000 / 0.000 | 0.000 / 0.000 | 0 |
| ring × 1 | 5.333 [5.333, 10.667] | 8.000 [8.000, 12.000] | 5.22222 | 5.58824 | 0.000 / 0.000 | 0.000 / 0.000 | 0 |
| ring × 8 | 5.333 [5.333, 10.667] | 8.000 [8.000, 12.000] | 5.22222 | 5.07752 | 0.000 / 0.000 | 0.000 / 0.000 | 0 |
| ring × 128 | 5.333 [5.333, 10.667] | 8.000 [8.000, 12.000] | 5.66667 | 5.00488 | 0.000 / 0.000 | 0.000 / 0.000 | 0 |

¹ Sum over all seeds and both transitions. Each moved key is counted once per transition if both endpoints belong to the surviving membership.

### Capacity envelope · 3/2 × mean

For each base membership, raise key 0's request share from 1/K to 100%. The interval is closed at both ends. The last column summarizes upper endpoints only among feasible seeds. The observations CSV gives exact fractions for all events.

| Method | Any feasible share | Uniform feasible | Configured share feasible | Maximum share, median [min, max] |
|---|---:|---:|---:|---:|
| MODULO | 0/8 | 0/8 | 0/8 | — |
| HRW | 0/8 | 0/8 | 0/8 | — |
| ring × 1 | 0/8 | 0/8 | 0/8 | — |
| ring × 8 | 0/8 | 0/8 | 0/8 | — |
| ring × 128 | 0/8 | 0/8 | 0/8 | — |

| Seed | HRW − ring128, uniform peak | HRW − ring128, request peak |
|---:|---:|---:|
| 11 | -5.3333 | -4.0000 |
| 23 | +0.0000 | +0.0000 |
| 37 | +0.0000 | +0.0000 |
| 53 | +0.0000 | +0.0000 |
| 71 | +5.3333 | +0.0000 |
| 89 | -5.3333 | -4.0000 |
| 101 | +0.0000 | +0.0000 |
| 127 | -5.3333 | +0.0000 |

HRW had a strictly lower uniform peak on **3/8** seeds. Changing the unit from keys to requests strictly reversed the ranking on **0/8** seeds. Zero differences are ties.

