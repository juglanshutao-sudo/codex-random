# Build record

## V0 · Interruption experiment

Goal: determine whether moving a GO off the sampling grid changes the new fade's origin. The small rational probe hands a 0→255 ramp over at 375 ms and fades down for 500 ms. Run `python3 evidence/v0/probe.py`; compare to [the recorded output](evidence/v0/result.txt). Origin is 765/8; at 500 ms output is 72. Starting from the last emitted 64 would give 48. V0 exercised a single channel.

## V1 · Rehearsal export

Implemented one-universe patch validation, sparse scenes, linear fades and snaps, exact handoffs, ordered byte frames, source tracing, a calling sheet and held-frame replay. The README commands reproduce all three outputs. The sample produces four GOs, three slots, ten frame times and twelve ownership rows. Six tests cover the canonical hand calculation, zero duration, endpoint alignment, malformed input and destination preservation. Captured results are under evidence/v1. V1 supports one duration per cue. The reference comparison identifies individual parameter timing as a possible later improvement.

## V2 · Validate readback columns

The independent reviewer reproduced a silent loss when duplicate CSV columns collapsed in the replay dictionary. I confirmed that a second timestamp column could even replace the reported frame time with a DMX level. Replay now validates every column name and unique patch address before inspecting frames. The three original CLI reproducers exit 2, and an added regression exercises eight malformed cases. All seven tests pass. See [V1 independent review](reviews/ordinary.md), [CLI evidence](evidence/v2/header-cli.txt) and [test run](evidence/v2/tests.txt).

## V3 · Per-channel delay and fade

Resolved the individual timing gap identified in V1. One GO can dim a light immediately, issue a delayed snap and delay a separate color fade. Source and onset time remain visible to the calling team, including across later sparse cues. The new stop/go regression also interrupts a previously scheduled movement while it waits. Run `python3 -B evidence/v3/compare.py` and `python3 -B -m unittest discover -s tests -v`. The ETC timing example in METHOD.md provided the delay and duration of the color transition. The measured shared-time baseline missed 13/15 sampled levels; discrete timing matched all 15. Original V1 exports reproduced byte-for-byte. All 11 unit tests passed. This is an offline rehearsal of DMX levels. Physical hardware timing and console file compatibility remain unverified.
