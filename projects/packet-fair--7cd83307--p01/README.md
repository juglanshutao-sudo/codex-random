# Deficit Clock

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

Replay a packet-arrival CSV through packet round robin (RR) and deficit round robin (DRR). Compare how many bytes each flow received before a common deadline, inspect queue delays, and locate the exact service decision responsible for a difference.

## Run

Python 3.10+ with the standard library. From this directory:

```sh
python3 clocklab.py examples/burst.csv --quantum 300 --horizon 1200 --out /tmp/deficit-example
python3 experiment.py --out /tmp/deficit-study
python3 -m unittest -v
python3 pilot.py
```

Each CSV row contains a nonnegative integer arrival time, a flow label and a positive integer packet size in bytes. File order breaks simultaneous arrival ties. Times use byte-times, the duration of transmitting one byte. Divide by link bytes per second to obtain seconds. RR dispatches one packet then rotates its backlogged queue. DRR charges each packet against the head flow's byte credit and grants a new quantum when that flow must rotate. An emptied queue loses its credit. New arrivals join the tail on activation. The nonpreemptive link has zero scheduling overhead and unlimited buffers.

## Read the exports

`service.csv` lists each packet ID (zero-based input row), dispatch and finish times, waiting time, and DRR credit immediately after charging. The run drains all packets. `summary.json` clips byte service to [0, horizon), counting partially transmitted packets. Busy share divides flow bytes by the observed busy bytes. p95 uses nearest rank and follows all packets that arrived before the horizon until dispatch, including those still waiting at the cutoff.

In the [example summary](evidence/replay/summary.json), voice received 80 bytes with RR and 160 with DRR by time 1,200. Its observed p95 queue wait fell from 1,710 to 250 byte-times. Follow packet IDs 5 and 6 in the [dispatch ledger](evidence/replay/service.csv).

## Reproduce the experiment

The [predeclared protocol](docs/protocol.md) pairs identical inputs across policies and specifies the falsifier. In 24 mixed-size pairs, equal byte quanta improved the small flow's absolute service-share error by 0.396–0.417 (median 0.408). The 24 original equal-size replays represent two distinct activation orders. Both matched across policies. A supplementary control varies two to four flows, batch order, backlog depth and idle intervals. All 24 distinct inputs produced matching full dispatch orders. [Supplementary control data](evidence/study/equal_controls.csv). With sparse bursts, per-seed p95 wait changed by −6,963 to −2,337 byte-times. Delay effects depend on arrival phasing, backlog and quantum. [Paired data](evidence/study/pairs.csv) · [Summary](evidence/study/results.json) · [Precedents](docs/references.md) · [Iteration record](docs/iterations.md)

## Quantum, short windows and delay reversals

Increasing the quantum can leave an entire short observation window inside one flow's visit. In all 24 mixed-size traces at Q=6,000, the first flow received the entire first 4,500 bytes. The median absolute share error then fell from 0.500 at time 4,500 to 0.00094 at time 96,000. In the burst traces, the same change from Q=1,500 to 6,000 reversed the sign of the p95 delay difference on every seed.

| Quantum (bytes) | Median burst p95 change (DRR minus RR, byte-times) | Seeds with higher DRR p95 |
|---:|---:|---:|
| 100 | −4,061 | 0/24 |
| 375 | −3,932.5 | 0/24 |
| 750 | −3,501.5 | 0/24 |
| 1,500 | −3,441.5 | 0/24 |
| 3,000 | −744 | 6/24 |
| 6,000 | +3,951 | 24/24 |

This follow-up reuses the same 24 workloads at each quantum. At Q=3,000, both signs occur, so the median misses a reversal seen by six seeds. A separate 61-packet witness shows the queueing mechanism. With two backlogged queues of 100-byte frames, Q=1,500 permits 15 consecutive frames per visit. Sparse packet C arrives one byte-time after the first dispatch and waits 2,999 under DRR versus 299 under RR. [Secondary design](docs/sensitivity.md) · [144 paired rows](evidence/sensitivity/quantum_pairs.csv) · [Witness ledger](evidence/witness/service.csv)

```sh
python3 sensitivity.py --out /tmp/deficit-sensitivity
python3 clocklab.py examples/latency-reversal.csv --quantum 1500 --horizon 6000 --out /tmp/deficit-reversal
```
