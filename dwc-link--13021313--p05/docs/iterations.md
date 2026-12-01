# Iteration record

## V0 | Probe a real archive

Question: do independently identified columns match when core and extension use different key indices? Run `python evidence/probe.py`. Reading columns 0 and 1 directly in the published Plazi fixture finds 10 core records, 47 occurrence rows and exactly one parent for each of the 47. The probe omits the other extension types; its saved output is in evidence/v0.json.

## V1 | Reopen and hand off findings

Implemented descriptor interpretation, dialect-specific row reading, physical line references, linkage statuses, a per-archive core index and an offline review sidecar. `python -m unittest discover -s tests -v` covers the Plazi oracle, nested ZIP, Latin-1/sparse columns/defaults, collisions, a malformed quote, output preservation, missing data and stale review decisions. The complete Plazi audit finds 10 core and 99 extension rows. Two core rows share an identifier, four extension rows refer to that ambiguous key, 17 lack a key and 78 link uniquely. Pending independent review. A potential improvement is guidance for diagnosing near-matching keys after a strict join fails.

## V2 | Preserve ancillary archive files following independent review

P08 reproduced a destructive destination choice on snapshot d740f787. An output inside an unpacked archive now uses an atomic create-if-absent operation; existing members, ancillary EML and symbolic-link entries are protected. A new regression preserves exact EML bytes, allows a fresh filename and rejects replacement even on a second run. Six unittest cases passed. Earlier reports may be intentionally replaced when saved outside the archive.

## V3 | Give orphan keys a verifiable repair lead

The publication workflow in the IPT guide requires publishers to correct source rows. V1 could report that an extension row was orphaned but gave the steward no candidate when capitalization, Unicode composition or boundary whitespace differed. Added a second lookup solely for review hints. It preserves each original spelling and row reference, returns all candidate core rows, and never changes the exact-join diagnosis. Interior punctuation, leading zeros and accent distinctions survive normalization.

Run `python -B evidence/check_hints.py` against a generated 20,000-row archive. A strict join resolves 8,000 extension rows and leaves 2,000 orphans. The new hint lookup identifies the seeded original core row for all 1,000 spelling discrepancies and gives zero suggestions for the 1,000 absent IDs. This controlled test measures stated transformations, not accuracy on unknown publisher errors. Seven regression cases also cover colliding Unicode spellings, preservation of metadata, and complete saved review/handoff. The published Plazi input retains its original 23 findings. Evidence is in v3.json, estuary-handoff.json and spelling-trace.json under evidence/.
