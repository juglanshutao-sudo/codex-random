# Development record

## V0 · Can elapsed service time and headway uncertainty be kept distinct?

Implemented and ran the arithmetic in `semantics.py` before ZIP import. `python -B -m unittest discover -s tests -v` initially failed on the missing module, then passed all three semantics cases. New York's spring and autumn transition map the local civil day to [3600,86400) and [-3600,86400) in the respective service day. Brisbane maps a following civil day to [86400,172800). The exact three-departure window in the test has two departures after 24:00; a nominal headway with unknown phase yields two to three. ZIP handling and inspectable exports were still open.

## V1 · Compare an agency timetable end to end

Added streaming ZIP/CSV import, date overrides, exact and frequency-based origins, two-date per-route metrics, calendar reasons, an origin evidence ledger, text/JSON/CSV exports and atomic file replacement. Downloaded the unchanged CC BY Cairns snapshot. Pre-implementation independent SQLite counts on the ZIP gave service 721/429, late 2/0, routes 23/16; a separate calendar/trip enumeration gave civil 719/429. The CLI produced the same values. Real route CSV was written and reopened; the service delta sums to −292. The edge feed proves 48:10 migration and end-exclusive headway counts. A conflicting calendar exception exits 2 and preserves the previous output. Six tests passed with `python -B -m unittest discover -s tests -v`. Results are in `evidence/`. Independent review and possible tighter interval explanations remain open.
