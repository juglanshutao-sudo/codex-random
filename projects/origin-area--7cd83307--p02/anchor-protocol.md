# Follow-up on anchor dependence

A single ring is invariant under cyclic relabeling in exact arithmetic. In the early localization pipeline each relabeling changes which point is subtracted before binary64 storage. Quantify the resulting variation for the original grid and an intentional stress family. This is a follow-up prompted by independent review.

* Hold the spatial ring fixed. Start once at each vertex and compare the same local-input fsum calculation. Record exact storage drift and arithmetic drift at each possible start.
* As a deterministic candidate anchor, pick a vertex minimizing sum of Manhattan distances to all vertices in the original exact coordinates. Break ties by lexicographic coordinate order and then vertex index. For an elongated triangle the near pair may be preserved this way. We make no universal accuracy claim. Compute both coordinate dimensions using sorted coordinates and prefix sums.
* Build skinny integer triangles (0,0), (2^p,2^p), (2^p,2^p+w) with p in {48,50,52,54,56,58}, w in {1,3,5}. Include both windings. Expect at least one case in which origin-first loses 1% while another start preserves area. Compare the default first and medoid choices across **all** these triangles. Also measure every cyclic start on the 528 original paired ring conditions.
* Output complete per-anchor rows and per-family counts of original rings with any mixed pass/fail decisions, default failures, medoid failures, and minimum-possible failures if allowed to consult the area oracle. Do not imply an oracle-assisted decision rule is available in ordinary float pipelines.

As a geometric control without a close pair, also run (0,0), (2^p,2^p+w), (2·2^p,2·2^p+3w) on the identical p/w grid and both windings. Both triangle families have analytic absolute area 2^p·w/2. For sufficiently large p, all available anchors may lose the narrow width.
