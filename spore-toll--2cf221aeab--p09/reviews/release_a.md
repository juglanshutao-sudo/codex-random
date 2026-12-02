# Spore Toll independent release review

Reviewer /root/release_a. Batch 20261201-2cf221aeab. Reviewed commit 3f6c4aae9d02b6257ab6d550ab953c30ba2f7c78 via per-file git show. Verdict **changes requested for custom print output**. Six issued campaign sheets playable.

I read the first supplied sheet without viewing code, and wrote up and completed the pencil route in blind.md first. Replaying C2, B2, B1 on campaign/01.json yielded rival A3, A2, then a win before reply, with enzyme 6, 5, 4. For a complete loss in campaign/02.json I replayed A1, B1, C1: rival B3, B2, C2, enzyme 3, 1, 0, no legal moves. The PDF reports six A4 pages and the printed rules cover affiliation, priority, costs and immediate victory. The separate route book agrees. The progressive route lengths are 3,3,5,6,7,8.

Read DESIGN, README, campaign files, search and edition implementations. The three referenced puzzle implementations inform the generation and verification methods. They do not imply any human skill calibration and the documentation correctly keeps that limitation. ./verify.sh passed all six rule tests and campaign regeneration. A fresh seed 303 tier 3 yielded identical JSON on two runs. Its shortest 8-move route replayed successfully; A2 is a losing opening while B3 and A4 can win. The fresh PDF opened and had a nonempty playable page.

## Finding A1 · A legal title extends off the paper

Set the first campaign board's title to 42 W characters (allowed by the validator) and run python3 spore.py print long-title.json long.pdf. pdftotext -layout long.pdf - yields 17 W characters on the page. The remaining 25 are outside the right edge. Fit the title to the available printable width or wrap it without overlapping lower sections. Acceptance requires all 42 allowed characters to be visible on one A4 page while the included campaign and its rules retain legibility.

## Finding A2 · Legal games can outlast the ledger

A valid board with width 5, cells R#P++#+++++++++++++F, enzyme 9, title Long play and priority containing all non-#PR offsets in row-major order permits a 16-turn win. Replay D1 E1 E2 D2 C2 B2 B3 A3 A4 B4 C4 C3 D3 E3 D4 E4. The rival passes throughout. The exported sheet always prints numbers 1–12. Four moves, four replies and four enzyme totals cannot be entered in the supplied rows. Size the ledger for the board's possible turn count, allocating extra rows or a continuation area as needed. Acceptance requires writable entries through the final turn for this legal route, with no clipping or overlaps.
