# P12 independent final retest

Verdict: **ACCEPT**. Private git archive of ad1f02195c3747ded6e30d7ee2449ecdd8116d73.

CLOSED the V1 grammar finding. On 1731/...-02-11, interpret returned the expected JDN 2353712 for /2, /32 and /1732; /732 exited 2 without a result. Both audit and collate marked the malformed row invalid with exit 1. ./verify.sh passed seven tests and the expected historical sample comparisons. I independently generated 160 groups of 1–4 readings with inclusive Gregorian ranges and uncertain cross-year interpretations, expanded each potential date into a Python set, and checked the CLI intersections/statuses against that set model. All matched. The 219,511-date datetime and inverse-calendar sweep and mixed multiline CSV checks also passed. Published excerpts distinguish the cited historical material, institutional interpretation and constructed conflict example.
