# Chalkback

Track a wrong answer back to the instruction that first changed a variable. Chalkback is an integer stack machine with source-line breakpoints, post-write watches, reversible instructions and a portable replay certificate. Python 3.10+ and its standard library suffice.

```sh
python3 chalkback.py debug examples/triangular.cb --script examples/lesson.cmd --export /tmp/lesson.json
python3 chalkback.py replay /tmp/lesson.json
./verify.sh
```

The lesson should sum 1 through 4. The first loop iteration stores 5 when the learner expects 4. The watch stops after step 12. One reverse step shows the old total of 0 and operand 5 ready to store. Inspect the instructions immediately before the store. Remove the bonus push and add, run again and check for output 10. The original yields 14. [Captured session](evidence/lesson.jsonl).

### Teaching at the terminal

Omit `--script` and type one command per line. Enter `quit` or EOF to export. Each reply identifies the next source line, current step and available reverse steps. A halted state parks on the halt instruction. The PC is a zero-based instruction index; line is a one-based physical source line. Inspect values with `state`.

| Command | Effect |
|---|---|
| step | Execute one instruction |
| back [N] | Undo N instructions atomically, default 1 |
| break LABEL or break LINE | Stop before reaching the named instruction |
| clear LABEL or clear LINE | Remove that breakpoint |
| watch NAME / unwatch NAME | Stop after a store creates or changes NAME |
| run [N] | Continue up to N instructions (default 10000); resume past a breakpoint once |
| state / quit | Print full state / finish |

### The machine

Whitespace-delimited assembly, one instruction per line. A preceding `name:` defines a label; text after `#` is a comment. Identifiers use ASCII letters, digits and underscores, starting with a letter or underscore. `push N`, `load NAME`, `store NAME`, `dup`, `drop` manipulate signed 64-bit integers. Binary operations consume lhs then rhs in their original stack order: `add sub mul div eq lt`. Division rounds down; comparisons emit 0 or 1. `jmp LABEL` jumps unconditionally. `jz LABEL` consumes the top value and jumps on zero. `print` pops one value into the output list. `halt` must execute explicitly. Faults preserve the prior state and undo history. A script fault exits with code 2; a terminal session lets you inspect or undo.

Undo retains deltas for the last `--history N` committed instructions (default 128). The operand stack and program output have their own lifetimes. A self-contained JSON certificate carries program text, step count, final state and a SHA-256 chain over executed instruction effects. Replay executes from the beginning and checks exact equality. This detects inconsistent edits and corruption. A party that can replace the whole certificate can generate another valid run. Breakpoint choices and erased branches are debugger actions; the certificate describes the current execution prefix. The JSON-lines lesson transcript separately records commands' observed effects. Maximum execution position is one million committed steps. CPU and storage measurements on real classes or other VMs have not been made.

### Sources and checks

All source, lesson and fixtures were written for this project. See [research and reference comparison](DESIGN.md) for the Thonny intermediate-state teaching workflow, pdb break/continue behavior and rr reverse execution. Source documents were read, none of these software packages was bundled. [Stages and validation](STAGES.md) and [regression suite](test_chalkback.py).

### Diagnose after the program has finished

Run the second lesson with a deliberately short three-instruction undo window.

```sh
python3 chalkback.py debug examples/triangular.cb --history 3 --script examples/rewind.cmd --export /tmp/rewind.json
python3 chalkback.py replay /tmp/rewind.json
```

`reverse-watch total` lands immediately before the most recent retained store that changed or created `total`. Rewriting the same value is skipped. A miss reports the oldest searchable step and preserves the current state. Use `seek N` to reconstruct the state after exactly N instructions and refill its bounded history, then repeat the search. Breakpoint and watch settings persist. Absolute seeking uses deterministic replay from the start, costs O(N) instructions and accepts 0 through the current step; ordinary step-back uses the retained deltas. A zero-size history supports seek but cannot search stored changes.

The [second transcript](evidence/rewind.jsonl) starts with output 14 at step 61. Seek to 12 and reverse-watch to expose the faulty write. Continuing stops on the same write because the forward watch is still enabled. The exported prefix at step 12 can be checked on another machine. [Prefix certificate](evidence/rewind.json).
