# Research and use case

Read on 2026-12-01. This project targets a student or instructor who starts with a valuation table, follows an envy graph on paper, then checks the resulting bundles. Public course and teaching software materials document that workflow. No user interviews were conducted.

| Material inspected | What it provides | What Vessel Divvy adds for this exercise |
|---|---|---|
| [RWTH Aachen, Algorithmic Game Theory course logbook](https://algo.rwth-aachen.de/lehre/agt/sommer26/agt26_logbuch.shtml) | Lecture 21 places EF1, round robin and envy-cycle elimination together, with notes on pages 8–14. | A runnable exercise and checkable homework output for this documented topic. |
| [Igarashi & Suksompong, IJCAI tutorial, slide 20](https://cs.stanford.edu/~warut/ijcai19-tutorial-part1.pdf#page=20) | The slide defines the directed envy edge, unenvied recipient and successor-bundle transfer. It specifies that the graph is acyclic before each gift. | Replays arbitrary named instances and records which agents qualified for every gift. |
| [Feige, Fair Division, Theorem 1.1](https://www.wisdom.weizmann.ac.il/~feige/AGT2024/8fairDivision.pdf) | Describes the LMMS algorithm and explains why strict improvements along the cycle allow repeated exchanges. It permits arbitrary choices when several recipients qualify. | Fixes those choices so two students using identical inputs can compare individual steps. |
| [Maudet, Fair Allocation of Indivisible Goods](https://github.com/nmaudet/fairdiv-indivisible-items) | A collection of teaching code illustrating fair division protocols, with a notebook and a stated PuLP dependency. | A narrow offline CLI using only Python's standard library and a separate certificate checker. |
| [FairPy README](https://github.com/erelsgl/fairpy) | A general Python library, with a named-item valuation example and an iterated maximum matching invocation. | A serialized, input-bound comparison-by-comparison explanation for one algorithm. |

A concrete difficulty appears when transcribing the rules. [Hoefer and Varricchio, §2.3.2](https://algo.rwth-aachen.de/lehre/agt/sommer26/folien/fairDivision.pdf#page=13) define edges from observer to envied agent, describe the recipient as unenvied in prose, then say “sink node” in their pseudocode. For that edge orientation the prose identifies a source. A worksheet that checks only final utility totals may miss a reversed graph or a backwards bundle rotation. The CLI exposes the candidate sources before the gift, and its three-agent fixture makes only one rotation direction improve everyone.
