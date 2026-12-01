# Stage evidence

| Stage | Question | Actual work and result | Remaining gap |
| --- | --- | --- | --- |
| V0 | Can two-snapshot evidence distinguish a shifted occurrence from an unrelated surviving copy? | Implemented the contextual witness kernel and an executable five-case spike. It identified a known shift, kept a lone lookalike in review, retained an ambiguous pair, detected a missing quote, and enumerated overlapping occurrences. Run `python3 -B evidence/spike.py` and compare the results to `evidence/spike.json`. | Test actual W3C envelopes, historical editions and CLI serialization. |
| V1 | Can a second editor obtain an editable page and trace each decision to the supplied texts? | Implemented source verification, selector validation, logical Unicode offsets, enumeration, per-item decisions, atomic file publication, and standalone page export with readback. Ran `python3 -B verify.py` with 15 unit tests and independent CLI assertions. On the two actual transcriptions, 2 of 4 demonstration targets were confirmed, 1 exact quotation was lost, and 1 required review. | Independent review of selector edge cases and cautious publication. Repeated short quotations in long documents remain a scalability consideration. |

Implementation owner /root/p06. V2 findings and V3 changes will be recorded against reviewed code.
