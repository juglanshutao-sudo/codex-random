# P14 final independent acceptance

Reviewed frozen revision `c12cec1824b43c164efa82f6f10b9c6b7934368b` on Linux, CPython 3.12.14. Reviewer /root/p01. Temporary output directories were separate from the snapshot.

**P14-R1 closed.** Repeated the original failure with U+2028, U+2029 and U+0085 inside one passage of a 15-document training set. Wrote two CRLF JSON Lines files, one with literal UTF-8 separators and another with JSON escapes. The ordinary train CLI accepted both and produced byte-identical models. Source inspection confirmed physical LF record iteration. Nine tests passed with `python3 -B -m unittest -v`.

**Validation of the final claims.** The default train command reproduced the V1 logical model digest f804d791e8d0bbe7a177c0c20246c06304ca9668549f9a7e8723855e1db50985. The explicit per-language model digest was b5dd0821488099c324eea68effb7e096cc02ef918a3a1f77ddcedc411bc625aa. Running `python3 -B evidence/compare_calibration.py` against this machine's six fresh locale files reproduced evidence/compare-v3.json byte-for-byte.

A second workflow built a plain-text review document from the 180 distinct normalized fresh catalog passages, ran both models through review and show, and independently counted each emitted suggestion against the catalog language. Every count in both complete confusion matrices matched the archive. The default accepted 38/180 and all 38 were correct. The optional calibration accepted 69/180 with 62 correct (89.86%). Its seven erroneous accepted labels all pointed to French. Wider coverage carries a measured loss in empirical precision. The held-out data contain software messages in three languages, so the comparison supports that corpus only.

Selected the first incorrectly accepted fresh suggestion, moved the model aside, corrected that segment through edit, and reopened through show. The final label changed, the stored scores and applied thresholds matched the original, and the recommendation remained visible. A subsequent reset restored the machine recommendation and preserved both revisions. Rejected rows persisted as null suggestions, with their reasons retained.

**Disposition.** Final implementation passes the stated scope; the previously reported valid-input defect is independently closed. No open blocking finding from this review.
