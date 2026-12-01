# Iteration record

## V0 | Probe a real archive

Question: do independently identified columns match when core and extension use different key indices? Run `python evidence/probe.py`. Reading columns 0 and 1 directly in the published Plazi fixture finds 10 core records, 47 occurrence rows and exactly one parent for each of the 47. The probe omits the other extension types; its saved output is in evidence/v0.json.

## V1 | Reopen and hand off findings

Implemented descriptor interpretation, dialect-specific row reading, physical line references, linkage statuses, a per-archive core index and an offline review sidecar. `python -m unittest discover -s tests -v` covers the Plazi oracle, nested ZIP, Latin-1/sparse columns/defaults, collisions, a malformed quote, output preservation, missing data and stale review decisions. The complete Plazi audit finds 10 core and 99 extension rows. Two core rows share an identifier, four extension rows refer to that ambiguous key, 17 lack a key and 78 link uniquely. Pending independent review. A potential improvement is guidance for diagnosing near-matching keys after a strict join fails.
