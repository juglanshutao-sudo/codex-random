# Iterations

## V0 · Can a map locate a loop without decoding sound?

The riskiest assumption was that the order list length located the first PCM byte. Four orders in OpenMPT's independent loader fixture would put sample 1 at 5180 by that rule. A physical pattern takes 1024 bytes and order zero recurs, so the three stored patterns predict 4156. An independent EOF-minus-sample-length calculation also gives 4156. The declared 64-word loop occupies 128 bytes at [4156,4284). Run `python3 evidence/probe.py` and compare [the result](evidence/v0.txt). This probe only handles the known single-sample fixture. The next step is parsing 31 slots, every row/channel, malformed geometry, and material outside the active order list.

## V1 · Complete inventory and export

Implemented the CLI, both layout candidates with exact-size checks, all 31 sample headers and explicit slot references in each unique stored pattern. The real upstream fixture reproduces its 1244-byte sample and 128-byte loop. Seven boundary/normal tests, plain-text report comparison, decoded JSON checks and negative CLI status checks pass with `./verify.sh`. A second run independently analyzes the historical Nebulos file into 58 pattern rows and nine material sample rows. Independent review requested; finer-grained provenance within a pattern remains a possible improvement.

## V2 · Respect sample boundaries

Reviewer p10 supplied a valid two-sample module whose PCM bytes spell ADPCM only across a slot boundary. The sentinel check now requires the full marker to lie inside the current slot. The standalone regression constructs the sample from its physical lengths and confirms both addresses. Actual packed ADPCM decoding remains outside the strict raw format.

## V3 · Trace explicit instrument references back to each cell

Added a slot inspection mode with the four original bytes, file offset, row, channel, order positions, period and effect fields for each occurrence. Repeated orders point back to one physical cell. The decoded upstream test fixture's slot-1 ledger is frozen and reconstructed through the CLI in verify.sh. Inherited instruments and playback control flow are beyond this static ledger.


### Attribution and original-author cross-check · 2026-12-02

`/root/p08` authored V0/V1. `/root` implemented V2/V3 after `/root/p10` supplied the counterexample. The [independent retest](reviews/p10.md) covers the corrected program SHA-256 `172a43ca137fbf44fda6f202095c5f31c9a8644f879e18b0ebcfb365bbb92694`.

On the pinned Nebulos source, `/root/p08` compared `python3 paula_map.py /tmp/nebulos.mod --slot 7` against a second parser, the local libopenmpt.so.0 C API. Iterating its 58 patterns × 64 rows × 4 channels and selecting `openmpt_module_get_pattern_row_channel_command(..., 1) == 7` returned exactly the same 115 (pattern, row, channel) positions. Enumerating all 96 orders with `openmpt_module_get_order_pattern` reproduced every occurrence’s order list, totalling 339 entries. All 115 reported hex strings matched four bytes read at their reported file offsets. The first was `00f07000` at 6240 (pattern 5, row 2, channel 2); the last was `02807000` at 46056 (pattern 43, row 58, channel 4). Project verification also passed all eight tests plus CLI snapshots. This is an additional author check.
