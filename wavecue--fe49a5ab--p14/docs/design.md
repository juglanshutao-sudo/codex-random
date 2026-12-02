# Design and references

The task starts after a sampler author identifies two regions of a sound worth looping. The hard parts are evaluating all channels at one shared pair of boundaries and rendering a cyclic overlap with exact frame accounting. A good join can still produce an undesirable rhythmic repeat, so both one-cycle audio and a repeated audition are deliverables. The unknown tested in V0 was whether measuring local phase and slope together can improve a stereo seam over a one-channel zero crossing.

| Source read on 2026-12-01 | Observation and implementation decision |
| --- | --- |
| [Audacity, Select at Zero Crossings](https://manual.audacityteam.org/man/select_menu_at_zero_crossings.html) | Audacity seeks rising crossings. Its manual explicitly describes a click persisting in one stereo channel when channel crossings differ. Our search considers both level and direction in every channel and preserves their timing. |
| [FFmpeg filters, acrossfade](https://ffmpeg.org/ffmpeg-filters.html#acrossfade) | This filter exposes overlap, sample-count duration and separate curves. WaveCue uses one explicit frame count and a linear blend, then rotates the retained body to produce one repeatable cycle. |
| [SFZ format, loop_end](https://sfzformat.com/opcodes/loop_end/) | SFZ's endpoint is inclusive. The practical notes describe off-by-one failures when moving sample markers between editors. Our ledger uses an explicit exclusive source end. For the exported loop its SFZ-relative inclusive end is output.frames−1. |

The Audacity and SFZ manuals document actual editing difficulties. They support the existence of this workflow. Automated joint search as a remedy is a design inference. We have no listener panel or outcome data from sampler authors.

Acceptance covers all supported widths, one/two/four channel search, agreement with a brute-force joint seam oracle, exclusion of inactive windows and exact reconstruction of the public instrument export by an independent WAV reader. Sample-level acceptance does not measure perceptual transparency.
