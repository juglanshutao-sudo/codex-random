# Development and verification record

## V0 · feasibility

The hard case was whether stop order could disambiguate a plausible wrong-side match. Enumerating four two-candidate stop visits yields a raw nearest chain of 0, 12, 7, 20 m and a monotone chain of 0, 12, 15, 20 m with squared error 1. Run `python evidence/probe.py`; see [captured output](v0.txt). The real-data probe found 27 visits and 241 shape vertices in the dated HSL feed. This changed the target from a toy coordinate matcher to a reader for independent shape/stop tables with numeric sequences and scale-aware output.

## V1 · complete audit path

Implemented ZIP/directory ingestion, WGS84-to-local-plane projection, independent and sequence-constrained fitting, JSON/table outputs, configurable threshold/exit status and data validation. The ordered candidate search matched an exhaustive discrete oracle. Eight tests exercised the HSL excerpt, sparse/repeated sequence handling, a reversed nearest match, the dateline, repeated vertices, ZIP equivalence, unknown trip, and automation status. Run `python -B -m unittest -v`; see [record](v1-tests.txt), [HSL output](hsl.txt), [hairpin output](hairpin.txt). Independent review pending at V1.
