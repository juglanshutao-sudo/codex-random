# P02 · Pin Compact · literature and inference review

Independent reviewer /root/history, 2026-12-01 UTC. This review concerns the registered handle-based compaction project in pin-compact--f9ea--p02. The protocol SHA-256 is `1ff15d5f192df46c11eb3bf57228598dce94327b14d63bc835d6ab4c2f8bca0c`, the references file is `95c800951b0e88d99b0009d270c01d04d63843b044f4d0d5c2a2a5fd19fe5d07`, and the V1 compact.py SHA-256 is `d1963d0dd8defd3fd35113701666790494182f9446aef745b84647d8e9fcba19` (commit 9ec2cfbeddd6499414670e4385a92053a8dff866).

## Source and question

I read Microsoft's description of moving surviving objects, and its qualification about large objects and copying costs. Oracle's JNI critical-array discussion explicitly allows disabling collection or returning a copy, so its API demonstrates the address-stability problem without specifying the simulated pin policy. SQLite documents copying through a temporary database and rewriting the original. Its contrasting storage mechanism helps define the reach of this fixed-capacity, stable-handle model. The repository's 63 historical project mechanisms contain no allocator compaction experiment. The comparison and archive are the contribution. The simulation cannot measure the pause time of any real runtime. [Microsoft](https://learn.microsoft.com/en-us/dotnet/standard/garbage-collection/fundamentals) · [Oracle JNI](https://docs.oracle.com/javase/8/docs/technotes/guides/jni/spec/functions.html#GetPrimitiveArrayCritical) · [SQLite](https://www.sqlite.org/lang_vacuum.html)

The hypothesis defines a deterministic threshold of one byte for the mean difference across a fixed set of 64 budget/layout cases. The two budgets for each seed share a layout. This tests a specific finite workload and metric.

## Independent V1 check

I read `evidence/v1/cases.csv` (SHA-256 `3c25e71f3e1d56f922096f6a136a49ee1c9ab62770c2181445096769ecbbc75e`) and recomputed the 64 paired differences directly. The mean was 2.875 bytes. I also used an independent recursive string enumerator. At every state, I found complete equal-handle runs (excluding '.' and the case's declared pins), vacated the selected run, and placed its full length in every affordable free destination, including overlaps with its previous location. The cache key was the resulting string, remaining budget and declared pins. Score was the pair (longest run of '.', negative sum of moved sizes), maximized lexicographically with no move as a candidate. Every available optimum and minimum-copy figure matched across all 16 oracle cases and seven controls (1,429 distinct cached subproblems). The registered scoped superiority conclusion passes.

The policies differ in traversal, permission to reorder movable objects and permission to cross a pin. The 2.875-byte effect compares these policies as given. I asked the author to compare a search restricted to the same side of each pin with all other greedy rules identical, and to retain both ties and adverse cases. The final intervention-specific inference awaits that follow-up.

**V1 disposition, 2026-12-01 UTC:** pass for the frozen primary result and sourced interpretation. Final signoff on post-review revisions is pending.

## Final independent review · 2026-12-02 UTC

I unpacked commit `ca8fadb5c87ba8ca0083b4b150d51165528a71fc`. Ten tests passed. I ran both `python -B run.py ablation --out <fresh-dir>` and `python -B run.py frontiers --out <fresh-dir>`. The V2 and V3 outputs matched the respective evidence directories byte-for-byte.

I built both greedy variants independently from strings of occupied bytes, enforcing the registered score and tie rules. The same-region variant rejected moves with a pinned byte between the source and destination. Final hole lengths and copied bytes matched for both policies in all 64 primary cases. The mean advantage over stable slide decomposes into 0.625 byte for the within-region change and 2.25 bytes for permitting crossing under the same greedy selection rule. This isolates the permission effect for these policies and layouts.

I also implemented a separate recursive string search, caching by (layout, remaining budget, pin labels, region restriction) and scoring each feasible move sequence by maximum free run then minimum copy cost. All 160 pairs of optimal largest-hole and least-copy values matched over 16 small heaps, five budgets and both permissions. The mean extra optimal hole lengths from permitting crossing, at budgets 0 through 4, were 0, 0.4375, 1, 1.125 and 1.25 bytes. The 64 primary large-layout cases have no optimality certificate. Stable handles and this fixed synthetic copy cost limit runtime inference.

Reviewed SHA-256 values: compact.py `ff03af41fdc216310732b570cce76c5d3911e9e86b613853766e1980f8fdc558`, followup.py `894e9851bb9577efb1baf8ae0650cd9cd723e1ad3dc3c30479ff1fa0d97e0d72`.

**Signed /root/history. Final literature and numerical inference verdict: pass.** The ablation and bounded exact check close the mechanism-attribution finding.
