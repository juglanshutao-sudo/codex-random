# Chalkback

Compare a learner’s program with a reference solution and find the first time they write different values to a chosen variable. Each result identifies the source line and execution step on both sides. Open either certificate at the reported step to inspect the operands and bindings. Requires Python 3.10+ and its standard library.

### Find the first wrong write

The two included programs attempt to sum the integers 1 through 4. Run them to create the certificates, compare writes to `total`, then inspect the states immediately before the differing stores.

```sh
python3 chalkback.py debug examples/triangular.cb --script examples/finish.cmd --export /tmp/student.json
python3 chalkback.py debug examples/corrected.cb --script examples/finish.cmd --export /tmp/reference.json
python3 chalkback.py compare /tmp/student.json /tmp/reference.json total --context 3
python3 chalkback.py inspect /tmp/student.json 11
python3 chalkback.py inspect /tmp/reference.json 9
```

The first write sets both totals to zero. On write **2**, the defective loop stores **5** at source line 13, step 12. The corrected loop stores **4** at line 11, step 10. The two inspect commands verify the full certificates and show the exact preceding states with operand 5 or 4 and total still zero. To inspect the resulting binding use steps 12 and 10. A comparison that successfully verifies both inputs exits 0, and reports equality or difference in `first_difference`. Invalid or inconsistent input exits 2. The JSON result includes the two certified execution digests. This aligns the sequence of writes; inserted assignments can shift later ordinals, and divergence in unrelated variables requires a separate query. [Actual comparison](evidence/comparison.json) · [Corrected source](examples/corrected.cb).

With `--context 3`, the same comparison shows the three instructions through each witness. On the left, `push 1` and `add` change the operand from 4 to 5 before `store total`. On the right, `load n` and `add` produce 4. Each recorded instruction includes the source line, instruction arguments, top three stack elements and full stack depth before execution, plus the named binding before and after. An unmatched write is paired with the last instructions of the other certified prefix, labeled `end-of-prefix`. If that prefix has zero steps, its frame list is empty. The range is 0–32, with 0 disabling excerpts; two matching write sequences have no divergence context. [Paired instruction windows](evidence/paired-context.json).

### How writes align

A changed expression can shift subsequent line numbers and instruction counts. Compare assignment number *k* on the left with assignment number *k* on the right. Both certificates are replayed through their declared end, even when they disagree early. The comparator streams committed stores and retains the first discrepancy and two counts. Default mode counts every store, including assignments of the prior value. Add `--changes-only` to omit unchanged assignments on both sides. A missing counterpart is represented by JSON null. A zero count on both sides means neither program wrote that variable within its certified prefix.

### Teaching at the terminal

Run `python3 chalkback.py debug examples/triangular.cb` and type one command per line. Enter `quit` or EOF to export. Each reply identifies the next source line, current step and available reverse steps. A halted state parks on the halt instruction. The PC is a zero-based instruction index; line is a one-based physical source line. Inspect values with `state`.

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

Unspool VM (registry event 45) and Chalkback both teach stack execution. Unspool traces each operation for backtracking. Chalkback retains a configurable number of small undo deltas, reconstructs older positions from source, verifies a portable execution certificate and aligns chosen-variable writes across two different programs. The implementation and benchmarks here cover Chalkback only. [Earlier registered mechanism](https://github.com/juglanshutao-sudo/codex-random/blob/lab/coordination/registry/20261201-33f78d6c/P13.json).
