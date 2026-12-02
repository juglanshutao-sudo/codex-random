# Independent alignment review · P12

Reviewer /root/p12; implementation owner /root/p11. I edited only this review. I reviewed V1 needle.py 2b3f90ee and cli.py 24638871 (SHA-256 prefixes) and independently repeated the public workflow against final needle.py 64ea433d and cli.py eb291f61.

## Data and model

I read data/prepare.py, each of the three corpora, the fit parameters, search and scoring code. For each of the three split pairs, the ID, verse reference and English/French segment-pair intersections were empty. The held-out split has three documents of sixteen links each and comes from the same translation pair and first-chapter sampling procedure as training. I independently refit the released 80 training links (56 one-to-one, 14 one-to-two and 10 two-to-one); model values exactly matched examples/model.json, including length ratio 1.019255 and log-ratio spread 0.134313. The fixed-parameter DP uses the same transitions, giving a more demanding baseline than line number. Fresh evaluate output matched evidence/holdout.json, with exact-span micro F1 0.384615 ordinal, 0.937500 fixed DP and 0.948454 trained DP. Only one more held-out span was correct with training. These data support a bounded example with inspectable errors; the margin does not establish general superiority across documents or languages.

## Defects closed

| V1 trigger and impact | Recommendation to owner | Independent final rerun |
|---|---|---|
| Reverse all 16 saved links of the corrected development alignment and preserve the document fingerprint. The score command returned 0 and awarded F1 1.0 to the invalid traversal. | Validate format, supported contiguous monotone spans, content and endpoints before scoring. | The same saved-file manipulation now exits 2 with “noncontiguous or unsupported alignment span”. Tests also reject truncated and altered stored text. |
| Rename the first training document to alias-GEN-1 and pass it alone to evaluate. V1 accepted all 16 labels as held-out. | Use content fingerprints independent of identifiers to catch exact reuse. | evaluate now raises “duplicate document content in training or evaluation” on the renamed item. The bundled split passes. Overlapping excerpts or paraphrases still require corpus review. |

## Verification

I executed train → align → review → score → align with saved locks → score against data/dev.json. Before correction 14/16 links matched (F1 0.875), after correction 16/16 matched. I parsed the exported TMX with ElementTree. It had 16 translation units with no filter and one with locked-only. I independently enumerated all 247 paths for source segment lengths [3,2,4] and target [1,2,4,1] under the fitted energy function. The two smallest costs equalled the reported best and alternative costs, and the largest absolute difference between normalized path-sum edge marginals and printed model marginals was 7.8×10⁻¹⁶. This verifies normalization of the model scores on the fixture; real-world confidence calibration is a separate measurement. All nine shipped unittest cases passed in the final runtime snapshot. Pass for the delivered supervised monotone text-alignment workflow.
