# Design and comparisons

## Intended use

A concurrency learner writes down which process can offer which communication next. They predict both outcomes of a small protocol, inspect the event where two listeners compete, save a minimal deadlock trace, then split the channels and check the resulting model. Capturing actor names exposes a choice that a channel-only trace conceals. The deliverable is a local CLI and a portable JSON graph. It runs offline with Python 3.8+ and no dependencies. Supplied model scripts and evidence are original.

The hard parts are retaining every legal partner even when paths converge and interpreting a capped graph correctly. The initial uncertainty was whether pair choice alone, without local branching or values, can yield both completion and deadlock in one short script. The prototype predicted a three-process example and enumerated its schedules before implementing graph search.

## Acceptance and controls

For the dispatch model, compare the graph against the two schedules derived by hand and by the suffix oracle. The model must have both outcomes. The repaired version must have only completion. A crossed-send protocol must show a zero-step deadlock. A diamond must preserve both incoming edges to its joint terminal. On all 9,261 scripts having three processes, two channels and zero to two actions per process, compare every reachable vector and labeled edge, and both minimum terminal lengths. Replay all returned witnesses. For one-state limits, a pending move that leaves the retained graph must make the result incomplete. Altering a participant or terminal counters must invalidate its certificate.

## External references inspected 2026-12-01

| Reference | Specific comparison | Remaining gap |
|---|---|---|
| [Go language specification, Channel types](https://go.dev/ref/spec#Channel_types) | The unbuffered case requires simultaneously ready send and receive operations. This supplies the blocking rule behind the crossed-send example. | Go also has values, buffered channels, channel closing and select. This language models only finite handshake order. |
| [Rust standard library, sync_channel](https://doc.rust-lang.org/std/sync/mpsc/fn.sync_channel.html) | The zero-bound case pairs a send with a receive before returning. Its single receiver can be used with cloned senders. RendezTrace records individual sending processes and additionally allows competing listeners. | Rust endpoint ownership and disconnection errors require richer local semantics. |
| [FDR 4.2.7 command-line manual](https://cocotec.io/fdr/manual/command_line.html) | Its machine-readable assertion and counterexample output and per-component behaviour motivated a portable trace that names participants and can be checked separately. | FDR also supports refinement, clusters and richer event/process structures. RendezTrace uses explicit graphs that can grow exponentially. |

The reference texts were read for comparison. The shipped examples contain no external source code, quotes, or dataset. Storage uses one counter tuple per retained state plus recorded edges, with the number of states bounded above by the product of one plus each script length. Work depends on the number of enabled pairs and on vector length. A state cap cannot bound the size of an individual process declaration or the number of pairs at a highly contended state.
