# Label Weave implementation plan

Audacity’s exported labels can overlap and include both intervals and points. Praat interval tiers are consecutive partitions and its point tiers require unique time positions. The transfer preserves the original ID and audit trail while separating overlaps into the fewest possible automatically allocated layers.

## V0

- Run a failing Node test for nested intervals, a tied point and quote escaping.
- Implement strict UTF-8 Audacity TSV ingestion, half-open interval partitioning, point allocation and long TextGrid export.
- Verify that no interval layer overlaps and the minimum number of automatic layers equals the maximum simultaneous count at a boundary event.
- Verify source line numbers, zero-length point semantics and Audacity frequency extensions.

## V1

- Add a browser transfer desk that shows source rows, links timeline selection to row details, supports tier moves and custom names, and lets users set the grid end.
- Export TextGrid, audit CSV and a portable project. Reopen the project and compare the TextGrid byte for byte. Verify that malformed input leaves the open project usable.
- Capture desktop/mobile screenshots of the imported state. Verify that the file workflow and narrow layout work in Chromium.

## Visual directions

| Direction | Spatial treatment | Decision |
| --- | --- | --- |
| Transcript folio | A soft paper reading column with captions in the margin and sequential review | Helps reading labels but hides time overlaps |
| Patch field | Interval clips on a dark audio-editing canvas with a flyout inspector | Makes timing prominent but reduces readability of small marks and audit material |
| Routing bench | Source lines on the left and a separate graph of links from labels to layers | Makes provenance explicit but introduces crossings and duplicated labels |
| Transit diagram | Time ruler over thin horizontal routes, with a linked audit table beneath | Chosen because route separation exposes the distinction between gaps, coincident points and multiple interval tiers |

The chosen design uses warm paper, navy headings and deep teal interval marks. Motion is limited to focus and selected states. Typography, measurement ticks, track labels and the audit table carry the visual hierarchy.
