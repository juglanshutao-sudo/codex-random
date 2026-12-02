# Tickwheel measurements

Supported within the six specified switch traces.

Every measured implementation matched every oracle event, including the final drain. The switch table spans the entire hold loop: initial, broad-delay and recovery phases.

| Population | Seed | Fixed-8 probes/hold | Adaptive probes/hold | Adaptive / fixed |
|---:|---:|---:|---:|---:|
| 32 | 11 | 7.66 | 2.51 | 0.328 |
| 32 | 23 | 7.81 | 2.20 | 0.282 |
| 32 | 47 | 7.70 | 2.17 | 0.282 |
| 128 | 11 | 6.86 | 2.14 | 0.311 |
| 128 | 23 | 6.81 | 1.93 | 0.284 |
| 128 | 47 | 6.89 | 1.89 | 0.275 |

## Work and observed elapsed time

Cell values are medians across population–seed cases for each workload. First take the median of repeated elapsed times within each case. Times depend on this Python process and machine. Counts exclude prefill and final drain.

| Tape | Queue | Bucket probes/hold | Key comparisons/hold | Migrations/hold | ns/hold |
|---|---|---:|---:|---:|---:|
| steady | heap | — | 11.54 | 0.00 | 1465 |
| steady | fixed-1 | 3.02 | 0.90 | 0.00 | 891 |
| steady | fixed-8 | 1.25 | 1.65 | 0.00 | 786 |
| steady | fixed-64 | 1.03 | 8.18 | 0.00 | 1167 |
| steady | adaptive-8 | 1.56 | 1.01 | 0.03 | 822 |
| ties | heap | — | 11.84 | 0.00 | 1520 |
| ties | fixed-1 | 2.19 | 14.73 | 0.00 | 1720 |
| ties | fixed-8 | 1.08 | 1.58 | 0.00 | 722 |
| ties | fixed-64 | 1.01 | 8.51 | 0.00 | 1194 |
| ties | adaptive-8 | 1.55 | 11.98 | 0.06 | 1544 |
| skew | heap | — | 11.59 | 0.00 | 1546 |
| skew | fixed-1 | 3.91 | 1.11 | 0.00 | 922 |
| skew | fixed-8 | 1.36 | 1.65 | 0.00 | 755 |
| skew | fixed-64 | 1.05 | 6.45 | 0.00 | 1113 |
| skew | adaptive-8 | 1.67 | 1.26 | 0.04 | 818 |
| switch | heap | — | 11.35 | 0.00 | 1400 |
| switch | fixed-1 | 38.34 | 8.80 | 0.00 | 3419 |
| switch | fixed-8 | 7.28 | 1.55 | 0.00 | 1173 |
| switch | fixed-64 | 1.76 | 3.71 | 0.00 | 980 |
| switch | adaptive-8 | 2.15 | 1.60 | 0.11 | 901 |

See [phase-resolved exploratory results](transitions.md) for matched controls, response lag, and rebuild costs.

The heap performs pair comparisons without visiting calendar buckets. Migration counts measure moved live nodes. Each rebin also allocates two bin arrays and traverses the old bin array. Counters have different units and are never added. Raw CSVs record input and output digests, width after each 128 departures, each timing repetition and measurement order. The deterministic oracle replays both the hold stream and complete final drain. Wall times include rebuilds but exclude setup, verification and drain.
