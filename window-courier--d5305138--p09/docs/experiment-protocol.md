# Frozen recovered V1 experiment protocol

Frozen 2026-12-02 before current-environment production restoration and runs.
Same hypotheses and matrix as the original lost V1; all evidence is regenerated.

H1: under fresh isolated session, explicit non-reused finite epochs, W<=M/2,
modeled detectable corruption and eventually successful needed DATA/ACKs, exact
in-order bytes are delivered. A single byte mismatch or wrong closure falsifies
the implementation claim; finite testing does not prove universal liveness.

H0 baseline to reject: W<=M/2 and a finite packet lifetime alone prevent stale
packets from aliasing after sequence reuse. Retain old DATA until seq reuse,
delay genuine next-generation DATA, and independently compare original bytes.
Epoch mode must reject the old identity. Also test an old ACK alias separately.

Primary matrix: 1537 bytes, value(i)=(73*i+19)%256; chunks 17/64; sequence bits
2/3/4; window 1 and half-space; seeds 0..7; profiles clean(delay1..3,RTO25),
impaired(DATA/ACK loss .2/.2, duplication .25, corruption .05, delay1..9,RTO25),
aggressive_RTO(same probabilities, RTO3). Exactly 288 conditions. Epoch16,
lifetime100, max_time100000, max_events200000. Preserve every row including
failures and trace hashes; preserve full bundles for first ten failures.

Edges: empty/one-byte/all-byte payloads, >20 wraps, capacity/capacity+1, invalid
window, total loss, both budgets, TTL L/L+1, ACK at exact RTO, final ACK loss,
same seed/equal replay, missing/extra/altered decision, output/event mutation,
actual CLI reopening and outside-source installation. Eventual failure is not
silently discarded or reclassified as success.

Ticks are abstract; no serialization bandwidth, congestion or competing flows.
Different timeout/window choices alter random draws, so performance numbers
are not paired same-fault comparisons. Correctness stress is the claimed result.
Independent review may add explicitly labeled post-freeze counterexamples.
