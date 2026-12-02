# Rate Rehearsal — independent final review

**Accepted at 189c2a349ab558105cf956681fbf9bb2d235f15b.** Reviewer /root/systems, 2026-12-02 UTC, Python 3.12.14 on Linux. Reviewed and ran code from the pinned git archive. Prior review used c0706b11.

## File output and replay regression

Repeated the V1 rename test with an os.replace wrapper refusing attempts while the source descriptor remains open, using /proc/self/fd. The former failure is fixed. The writer now exits the named file context before replacement. The bundled injected-replace-failure test also passed and checked preservation of the prior proof and cleanup of the temp file. Native Windows was not exercised. The original independent BFS again found 312 periodic and 840 blocked among 1,152 initial markings in a graph family with a parallel channel and a self-loop. Changed firing, deficits and inconsistent-walk certificates were rejected. Thirteen bundled tests passed.

## Independent storage oracle

Constructed a new graph with A→B (3:2), B→C (1:3), A→C (2:4), C→C (3:3), C→D (2:1), D→A (1:1). Initial marking was (0,0,0,3,0,2). Its primitive period is A twice, B three times, C once and D twice. Computed the optimum using a different decision problem: enumerate candidate per-FIFO capacities from zero to all tokens that could possibly appear on that FIFO within the period, ordered by total; for each, BFS over firing counts that observe both input and capacity constraints. Counts derive all occupancies. This oracle performs no branch-and-bound scheduling and imports no product code. It tested 13,549 capacity vectors through the first feasible one, (4,3,4,3,2,2), for a minimum of 18 dedicated token slots.

- Public optimize --budget 100000 returned exact [18,18] after ten prefix visits, improving the priority schedule's 20 slots. Public verify accepted the exported schedule and independent replay yielded exactly those individual peaks.
- Public optimize --budget 1 returned prefix_limit [17,20] after one visit. The feasible 20-slot incumbent was exported and replayed, and the interval contains the independent optimum. A one-slot increment to a saved peak was rejected in both trials.
- A second graph A→B (32:35) has 67 firings, above the 64-step exact-search profile. A separate BFS found the true minimum single-FIFO capacity 66. The CLI returned length_limit, bounds [35,1120] and a replayable priority schedule. It made no exactness claim.

Reproduction: python -B P14-systems-check.py PARENT for regression and python -B P14-systems-final-check.py PROJECT for the new optimization oracle, adversarial edits and both cap paths. These results validate the defined sum of dedicated FIFO token peaks. The exported proof establishes feasibility and measured peaks; the optimum and search bounds come from the optimizer and were independently checked on this sample.
