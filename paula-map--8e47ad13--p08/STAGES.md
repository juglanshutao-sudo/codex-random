# Iterations

## V0 · Can a map locate a loop without decoding sound?

The riskiest assumption was that the order list length located the first PCM byte. Four orders in OpenMPT's independent loader fixture would put sample 1 at 5180 by that rule. A physical pattern takes 1024 bytes and order zero recurs, so the three stored patterns predict 4156. An independent EOF-minus-sample-length calculation also gives 4156. The declared 64-word loop occupies 128 bytes at [4156,4284). Run `python3 evidence/probe.py` and compare [the result](evidence/v0.txt). This probe only handles the known single-sample fixture. The next step is parsing 31 slots, every row/channel, malformed geometry, and material outside the active order list.

## V1 · Complete inventory and export

Implemented the CLI, both layout candidates with exact-size checks, all 31 sample headers and explicit slot references in each unique stored pattern. The real upstream fixture reproduces its 1244-byte sample and 128-byte loop. Seven boundary/normal tests, plain-text report comparison, decoded JSON checks and negative CLI status checks pass with `./verify.sh`. A second run independently analyzes the historical Nebulos file into 58 pattern rows and nine material sample rows. Independent review requested; finer-grained provenance within a pattern remains a possible improvement.

## V2 · Respect sample boundaries

Reviewer p10 supplied a valid two-sample module whose PCM bytes spell ADPCM only across a slot boundary. The sentinel check now requires the full marker to lie inside the current slot. The standalone regression constructs the sample from its physical lengths and confirms both addresses. Actual packed ADPCM decoding remains outside the strict raw format.

## V3 · Trace explicit instrument references back to each cell

Added a slot inspection mode with the four original bytes, file offset, row, channel, order positions, period and effect fields for each occurrence. Repeated orders point back to one physical cell. The decoded upstream test fixture's slot-1 ledger is frozen and reconstructed through the CLI in verify.sh. Inherited instruments and playback control flow are beyond this static ledger.
