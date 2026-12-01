# Iterations

## V0 — repeated controls and a missed punch

Goal: establish whether a repeated control can be aligned without giving a missed punch a fabricated time. The independent enumeration in `evidence/v0.py` uses a literal five-leg card and lists both possible visits for an unmarked repeat. It confirms that the leg after a missing endpoint is also unknown. The probe omits real XML parsing and ranking. Run `python evidence/v0.py`; its preserved output is `evidence/v0.txt`.

## V1 — one-course review

Goal: move from one literal card to a runnable coach’s report. The CLI reads namespaced XML, groups by race and assigned course, aligns verified visits, quarantines timing inversions, ranks eligible legs and exports endpoint provenance. The 12 test cases include a hand-scored field and all 480 combinations of length-4 binary courses with observations of lengths 1 through 4. The independently authored IOF butterfly sample verifies actual interchange. The bundled course passed the official XSD using lxml. See `evidence/v1-tests.txt`, `evidence/external-check.txt` and the SHA-256 manifests.

Residual limits: board-style score events and relays need other data models. A known-loss subtotal alone does not measure a missing interval. A future two-runner comparison could time a complete interval between shared anchors and preserve the ambiguity of the legs within that interval.
