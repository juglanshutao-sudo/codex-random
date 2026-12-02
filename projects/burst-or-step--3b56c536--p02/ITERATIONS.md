# Iterations

## V0 · Direct feasibility probe

**Goal.** Check whether a cap can suppress isolated excursions and still recover a persistent change. **Change.** Enumerated all 4,096 cut masks for each length-13 noiseless record, minimizing over three discrete levels on each slice. **Test.** `python3 v0/probe.py` reproduces [raw outcomes](v0/raw.json) for durations 0, 1, 2 and 3. Both fitted the persistent cut at 8. At penalty 2.7 and cap 2.25, squared loss cut around every pulse. The capped method paid for two cuts only at duration 3. **Remaining.** The deterministic illustration gives neither a noise sensitivity measure nor an efficient fitting procedure.

## V1 · Held-out paired study

**Goal.** Test the predeclared isolated-pulse hypothesis and locate a detection transition. **Change.** Added cumulative losses, exact finite-grid optimal partitioning, minimum length, one-to-one boundary attribution, fit/study CLI, paired noise and identical-observation state controls. Wrote the held-out protocol before running these seeds. **Test.** Author ran `python3 -B verify.py` on CPython 3.12.14. The solver agreed with 432 cut-mask oracle cases, reconstructed all paths and matched 100 independently enumerated assignment cases. The CLI reproduced 816 rows plus saved aggregates, thresholds and fitted example. The plot was rendered and inspected. **Outcome.** Capping reduced mean isolated-pulse extra cuts from 1.917 to 0. Both methods recovered the persistent step in all 48 paired isolated cases. The shortest tested capped majority duration was 4 for both pulse levels. **Remaining.** Independent review is pending. A single manual penalty leaves uncertainty about whether the apparent transition survives nearby choices.

### V2 — numerical output and protocol alignment

The methods reviewer observed a positive exact loss reported as zero for a 1e−200 residual. The fit now rejects an unrepresentable positive JSON objective with a diagnostic. The literature reviewer changed the matching tolerance to zero and obtained an export that still described a one-sample tolerance. The export now derives its event rule from the resolved tolerance and its decision rule from the implemented estimator. Recorded primary fits did not change. The executable regression creates the tiny fit and runs a zero-tolerance protocol. It also reproduces every main trial.

### V3 — empirical penalty and cap sensitivity

The original run held penalty and cap fixed. A new paired sweep records all 5,184 event observations over nine penalty/cap combinations. Checked byte-for-byte regeneration and compared the 18 amplitude/parameter thresholds with an independent two-cut cost calculation derived for isolated noiseless pulses. The observed threshold depends on both parameters; two experimental cells have no majority within the duration range.
