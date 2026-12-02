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

## Worked external teaching case · A Tour of Go, Channels

Read on 2026-12-02. The Go Authors' *Channels* exercise divides a six-element slice in half. Two calls to the same worker function run concurrently, each sending one subtotal on a shared unbuffered integer channel. Main receives twice and prints the two subtotals and their sum. The Tour's original workflow is to run the example and inspect one printed ordering. A learner asking which worker could supply the first value needs to examine both eligible senders. We used the 24-line `channels.go` example on the website repository's master branch as read on that date. The repository publishes the source under a three-clause BSD license. [Tour lesson](https://go.dev/tour/concurrency/2) · [Source read](https://raw.githubusercontent.com/golang/website/master/_content/tour/concurrency/channels.go) · [License](https://github.com/golang/website/blob/master/LICENSE)

We hand-transcribed the communication into the following three processes. The two worker names label the slice halves so the event log can identify the sender. Main receives twice on the same channel. Run from the project directory in a POSIX shell. Only the temporary inputs and outputs are created.

```sh
work=$(mktemp -d)
cat > "$work/sums.rv" <<'MODEL'
FirstHalf:  !sum
SecondHalf: !sum
Main:       ?sum ?sum
MODEL
python rendeztrace.py analyze "$work/sums.rv"
python rendeztrace.py analyze "$work/sums.rv" --json > "$work/graph.json"
python - "$work/graph.json" <<'PY'
import json
import sys
with open(sys.argv[1]) as source:
    graph = json.load(source)
for e in graph["edges"]:
    print(e["from"], "->", e["to"], e["send"], "->", e["receive"], "on", e["channel"])
PY
python rendeztrace.py witness "$work/sums.rv" complete > "$work/finish.json"
python rendeztrace.py replay "$work/sums.rv" "$work/finish.json"
```

Observed graph summary and edge listing:

```text
exhaustive | 4 states | 4 retained edges | 0 omitted edges
0 -> 1 FirstHalf -> Main on sum
0 -> 2 SecondHalf -> Main on sum
1 -> 3 SecondHalf -> Main on sum
2 -> 3 FirstHalf -> Main on sum
```

Both first-sender choices can complete after exactly two rendezvous. The default certificate selected FirstHalf followed by SecondHalf. Replay verified the final counters `[1, 1, 2]`. As a separate debugging trial, we changed only Main's receive count from two to three:

```sh
sed 's/?sum ?sum$/?sum ?sum ?sum/' "$work/sums.rv" > "$work/extra.rv"
python rendeztrace.py analyze "$work/extra.rv"
```

The mutated model still has four states and four edges. Its shortest deadlock occurs after two events. The report identifies `blocked: Main at action 3 (?sum)` and completion is unreachable. The unmodified model has no reachable deadlock. Reading the graph thus exposes both possible sender orders in one run, and the deliberate mismatch gives a specific action to inspect.

The model starts after both workers have been launched and projects local arithmetic onto one send per worker. Slice processing, the values 17 and −5, the printed total 12, scheduling time and Go's runtime behaviour on main's exit are outside its state. The recorded executions above used the RendezTrace CLI. The comparison to the original exercise was made from its published Go source.
