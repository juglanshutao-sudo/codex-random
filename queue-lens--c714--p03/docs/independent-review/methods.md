# G2 independent method review · Queue Lens

**Pass.** Frozen commit `13d1100e8a522287194d8f56bbc999cf70bf6903`. Reviewer `/root/methods`, using the read-only snapshot. I did not write or edit the simulations, controls, analysis, or results. Linux, CPython 3.12.14. Run 2026-12-01 UTC.

## Design and implementation

The arrival and clock estimates in each pair use identical FCFS events, queue discipline, time window, and complete empty-start history. Durations use calendar time and arrivals use prearrival occupancy. The three designs share a measurement pipeline. Separate arrival/service PRNG streams implement each random model. Importantly, the renewal negative control also changes service distribution and load. Its zero arrival-busy rate follows deterministically from its minimum interarrival time exceeding service, so a single-factor causal interpretation across all three conditions would exceed the design. The homogeneous and alternating models share mean service and average offered load. Primary uncertainty is estimated between 20 independent runs on their paired differences. The secondary decomposition is explicitly exploratory and reuses the frozen raw trajectories without fitting parameters to test outcomes.

## Commands and outcomes

From the project root, temporary outputs under `/tmp/c714-g2/P03`:

```sh
python -B -m unittest -v
python -B study.py /tmp/c714-g2/P03/study
python -B phase.py study /tmp/c714-g2/P03/study/traces.zip /tmp/c714-g2/P03/phase
diff -qr evidence/study /tmp/c714-g2/P03/study
diff -qr evidence/phases /tmp/c714-g2/P03/phase
python -B /workspace/c714-reviews/P03/methods-probe.py
```

Nine tests passed, and the generated ZIP, tables, and summaries matched both original directories byte-for-byte. Average paired differences and 95% Student intervals were −.00096 [−.00784, .00592], −.69912 [−.70034, −.69791], and +.17378 [.16685, .18071]. The secondary composition estimate was +.17953723 and the within-phase contribution −.00575924.

I independently reconstructed completions from each archived arrival and service pair. My oracle sorted all arrivals and departures into a single chronological event list (departures first on ties), integrated the constant occupancy between consecutive events clipped at both window boundaries, and counted each arrival's preevent state. It did not import the project for the primary replay. Across 60 traces, 120 window measurements, 73,017 arrival observations including observations reused by the short windows, and 1,410 evaluated state/window combinations, all raw occupancy counts, durations, busy fractions and signed gaps matched exactly. An additional hand-specified burst used jobs (arrival, service) = [(0,3),(1,.5),(1,2),(3,1),(5,2.5),(8,4),(8,.5)] on [1,8), with alternating block length 2.5. Both arrivals at the open right endpoint were excluded. The direct total gap was 0 and the phase reconstruction agreed within 5.56e-17.

## Disposition

All three frozen criteria pass, and the time/arrival difference is traceable to raw denominators. No leakage from true generating conditions into the estimator or material implementation issue was found. The short window in the alternating experiment spans one high-rate block, as documented. The fixed-seed Student intervals and observational decomposition support the stated simulation setting.

The independent probe is distributed alongside this report, takes no arguments, and runs from the frozen project root. Its custom fixtures, where used, are generated inside a temporary directory. SHA-256 `2a232191bb02ff8a7817f56af4e859403af5df380658f0fc6c95db6b0e66b281`. [Portable probe](methods-probe.py)
