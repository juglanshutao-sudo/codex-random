# Development record

## V0 · Can elapsed service time and headway uncertainty be kept distinct?

Implemented and ran the arithmetic in `semantics.py` before ZIP import. `python -B -m unittest discover -s tests -v` initially failed on the missing module, then passed all three semantics cases. New York's spring and autumn transition map the local civil day to [3600,86400) and [-3600,86400) in the respective service day. Brisbane maps a following civil day to [86400,172800). The exact three-departure window in the test has two departures after 24:00; a nominal headway with unknown phase yields two to three. ZIP handling and inspectable exports were still open.

## V1 · Compare an agency timetable end to end

Added streaming ZIP/CSV import, date overrides, exact and frequency-based origins, two-date per-route metrics, calendar reasons, an origin evidence ledger, text/JSON/CSV exports and atomic file replacement. Downloaded the unchanged CC BY Cairns snapshot. Pre-implementation independent SQLite counts on the ZIP gave service 721/429, late 2/0, routes 23/16; a separate calendar/trip enumeration gave civil 719/429. The CLI produced the same values. Real route CSV was written and reopened; the service delta sums to −292. The edge feed proves 48:10 migration and end-exclusive headway counts. A conflicting calendar exception exits 2 and preserves the previous output. Six tests passed with `python -B -m unittest discover -s tests -v`. Results are in `evidence/`. Independent review and possible tighter interval explanations remain open.

## V3 · Explain the exception itself and recover unusual civil midnights

The two-date V1 comparison could isolate a changed route, but it did not measure how much each exception altered the same day's weekly base. Added `--format drivers` to compare the weekly counterfactual and the effective calendar by service and route, including no-op overrides. The Christmas comparison distinguishes day-to-day change from a within-day override. Cairns has 1,442 unconstrained weekly origins, 429 effective, and −1,013 from overrides; the comparison with the earlier Friday is −292.

Added local datetimes with UTC offsets to the origin ledger, so a night departure’s destination date is visible even if it is outside either requested date. Kept summary exports from allocating a per-origin ledger. A historical counterexample exposed a limitation in the original single-midnight interval: in St John's in 2006 the clock returned from 00:01 to the previous date. Replaced the single cut with the exact union of UTC intervals. The first minute after midnight on 2006-10-29 spans service seconds [−3600,−3540); the remainder spans [0,86400). Samoa's skipped 2011-12-30 has no intervals. Cross-checks compare membership directly with IANA zone conversion every 19 seconds around the backwards boundary. These additions brought the full suite to ten passing tests. The fixed Cairns reports remain reproducible; non-exact headway ranges continue to depend on the stated phase model.

## V2 independent review and post-V3 corrections

Independent reviewer `/root/p06/gtfs_review` exercised the frozen V1 and V3 source trees, including an independently constructed historical Newfoundland feed. The V1 civil-midnight misclassification of a fixed 24:30 departure was corrected in the V3 interval work above. The independent reviewer enumerated every one of 7,200 possible phases of a 24:00–25:59 frequency window with two-hour headway. During that particular midnight rollback the local date has two disjoint intervals. V3 counted a possible departure in each slice separately, reporting up to two for one window that could only yield one. The corrected classifier sweeps circular phase residues shared by all selected intervals and by their complement. Added exhaustive small-period regression comparisons to direct phase enumeration.

A second finding concerned a route whose only short nominal window may contain zero departures. The default summary now reports its active route count as 0..1 and JSON includes explicit bounds. An empty route filter now returns an error. The checked-in 110N night ledger now uses the date pair in the startup instructions, showing the same departure carried into the following civil date. The 12-test suite passes after these changes. Source version, independent review, raw probes and retest belong to the batch review record.


The independent reviewer rechecked Git-compatible source tree `63324b3d22431a2cb64bf12cf1510565c33d9777`. All five findings were closed. The recheck matched 320 reopened ledger bounds against an exhaustive integer-phase oracle, matched all 50 Australia/Lord_Howe route/day metrics and regenerated all four Cairns artifacts byte for byte. [Independent report](independent-review.md)
