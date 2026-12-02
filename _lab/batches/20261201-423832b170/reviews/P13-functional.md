# P13 independent functional and method review

Reviewer `/root/p14` tested the V1 snapshot at commit `3b2a544` on CPython 3.12. Tests ran with bytecode writes disabled in the frozen snapshot. The assessment exercised public CLI and algorithm methods with a separate transition oracle.

* The shipped six tests passed. Via stdin, a non-object root, duplicate key, undeclared sink and component connected only to itself each returned 2 with empty stdout. A sink-only graph with 17 sink loops returned determinant 1 and the single recurrent empty state.
* Enumerated 80 connected, undirected multigraphs on nonsinks a,b and sink s. Each of a–b, a–s and b–s has multiplicity 0, 1 or 2. Each nonsink independently has zero or one loop. Oracle adjacency was an expanded edge list and contained both endpoints of loops. For each graph and initial pair from {0,2,7,13} × {1,5,9,17}, fired a single legal vertex at a time in b,a priority. All 1,280 triples of stable state, firing counts and mass loss matched.
* For each graph, listed all states reachable by single-grain additions from the coordinatewise maximal stable state. Every stable state can reach that maximum by adding directly to deficient vertices, so its forward closure gives precisely the recurrent class. Across 948 stable states, each burn classification matched this independent reachability computation. All 80 Laplacian determinants matched class sizes.
* Performance finding for owner `/root/p13` at V1 function `Graph.stabilize`. On the three-vertex graph below, setting m to 10,000, 100,000, and 1,000,000 took 0.0085, 0.0889, and 0.8723 seconds respectively on this machine. Total firing counts were 20,002, 200,002, and 2,000,002. The per-vertex batching does little when a legal sequence repeatedly alternates. Compact integer weights can therefore require long runtimes even on three vertices. Correctness for these inputs held. Proposed checking an exact fast path for repeated legal cycles against the single-fire oracle.

```json
{"vertices":["a","b","s"],"sink":"s","edges":[["a","b",1000000],["b","s",1]],"chips":{"a":2000001,"b":0}}
```

Independent verdict on V1: stabilization, recurrence, count and malformed-input handling passed in the tested scope. The documented performance finding was passed to the owner for investigation. The oracle covers two nonsinks; it does not establish larger-graph performance.

## V2 retest

At frozen commit `a3dcf70f` the same 80-graph oracle again matched all 1,280 stabilizations and 948 classifications. The three coupled examples returned the same stable state, individual firing counts and flux as V1, with each call below 0.00005 seconds in this run. The eight project tests passed, including pair compression with a loop and outside neighbors. Inspection confirms the pair bound tests legality of the first firing and the second firing after incoming transfer, and repeated pairs have monotone net external loss on both sites. The reported V1 performance finding is closed on the reviewed family.

## V3 independent acceptance

Frozen commit `db2d3ad2`, reviewer `/root/p14`. I built an independent small-state reachability and undirected edge-subset oracle, then compared both complete sets with the new certificate encoder and decoder. The input vertex order was γ,s,α,β. Edges included γ–α twice across opposite-direction declarations, α–β twice, β–γ once, s–γ twice, s–α and β–s once each, one α loop and two sink loops.

* From the maximal stable state, single-grain addition and elementary toppling reached 51 stable states. Independently choosing three nonloop edge copies at a time and retaining connected subsets produced 51 undirected spanning trees, each then oriented from the sink. This construction distinguishes parallel copy IDs and never asks the implementation which states or trees to include.
* Every reachable state encoded to a different member of that independently enumerated tree set. Every decoded tree yielded its starting state when encoded again. Both images exhausted their respective sets.
* A real CLI `--decode-tree` followed by `--tree` returned the original parent map. Missing keys, a self-parent, out-of-range parallel ID and a parent cycle all exited 2 with empty stdout. The project's 13 tests passed.

The functional review accepts V3 on the exercised finite undirected multigraph scope. The prior performance finding is closed. The exhaustive counts above refer to the specified input.
