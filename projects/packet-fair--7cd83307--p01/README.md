# Deficit Clock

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

The [predeclared protocol](docs/protocol.md) pairs identical inputs across policies and specifies the falsifier. In 24 mixed-size pairs, equal byte quanta improved the small flow's absolute service-share error by 0.396–0.417 (median 0.408). All 24 equal-size controls reproduced identical packet orders. With sparse bursts, per-seed p95 wait changed by −6,963 to −2,337 byte-times. Delay effects depend on arrival phasing, backlog and quantum. [Paired data](evidence/study/pairs.csv) · [Summary](evidence/study/results.json) · [Precedents](docs/references.md) · [Iteration record](docs/iterations.md)
