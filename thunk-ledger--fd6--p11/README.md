# Thunk Ledger

See which occurrence of a variable actually computes its value. Write one closed expression and run it under call-by-need and call-by-name. Each run records the result, the variables it demanded, the source location of each demand, and the computations it reused.

## Try it

From this directory, use Python 3.10 or newer. The project uses the standard library. Verification used CPython 3.12.14 on Linux.

```sh
python3 thunk.py examples/diamond.tl
python3 thunk.py --trace examples/caller-and-closure.tl
python3 thunk.py --json examples/diamond.tl > diamond-run.json
python3 thunk.py -s need -e '((fn x (+ x x)) (probe work 7))'
python3 thunk.py --help
python3 -m unittest -v
```

The diamond returns **44** under both strategies. Its shared leaf computes 7. In the call-by-need run, the left branch starts the leaf and the right branch hits its cached value. In the call-by-name run, demanding the function argument twice replays both branches and evaluates the leaf four times. Compare the rows for `leaf` and `x` in the [recorded run](evidence/diamond.txt) or inspect the [machine-readable trace](evidence/diamond.json).

| Example | What to inspect |
| --- | --- |
| [Discarded argument](examples/discard.tl) | The function returns 42. The cell for its argument records zero forces. The expensive probe and division by zero stay dormant. |
| [Lexical capture](examples/caller-and-closure.tl) | The function captures one binding named x. Its argument captures another. Their sum is 34. |
| [Mutual cycle](examples/mutual-cycle.tl) | Both strategies stop at line 3, column 17. The cycle witness excludes the caller `tail`. |
| [Countdown](examples/countdown.tl) | Ordinary recursive calls can terminate. Both strategies sum the integers from 1 to 8. |
| [Unbounded recursion](examples/forever.tl) | Run with `--budget 60`. The fresh calls exhaust their evaluation budget. |

## Language

```text
expression ::= integer | identifier
             | (fn parameter expression)
             | (expression expression)
             | (letrec ((identifier expression) ...) expression)
             | (if0 expression expression expression)
             | (operator expression expression)
             | (probe label expression)
operator   ::= + | - | * | //
```

Use semicolons for line comments. Identifiers use ASCII letters, digits, hyphens and underscores, starting with a letter or underscore. Keywords and operators are reserved. The reader rejects free variables throughout the expression. Each recursive group contains at least one distinct binder. All bindings in the group see each other, including themselves. Nested scopes may shadow outer bindings.

An application takes exactly one delayed argument. A function body sees its definition environment extended with a fresh cell for the parameter. The delayed argument sees its caller's environment. Both strategies evaluate the operator before entering the body. Arithmetic forces its operands left to right, `//` rounds down, and `if0` evaluates only the branch selected by the integer test. A function is already a value. A returned function displays its parameter and source site.

`(probe label expression)` increments the count for a static label each time execution enters the probe, then evaluates the expression. Labels are independent of variable bindings. Probes make work visible without changing the returned integer or function.

## Read a demand

A **cell** is one dynamic binding. Its allocation ID distinguishes separate calls to the same parameter. A **demand** is one variable lookup at a particular source site. The text table gives forces, starts and cache hits. An attempted re-entry counts as a force and yields a cycle. Under call-by-name a successful evaluation restores the suspension. Under call-by-need it replaces the suspension with the value. An unused cell stays suspended.

In the JSON document, `source` contains the exact program and `runs` lists the chosen strategies. Each event's `site` is a 1-based line and character column. At a `force` event, follow the `active` demand ID to the enclosing force and repeat to recover the causal chain. A null parent marks a top-level demand. On the diamond, the force of `leaf` at 3:19 runs inside the force of `left`, which runs inside the force of `x`. A `hit` ends demand immediately. A `finish` records the state after evaluation.

The interpreter uses an explicit continuation stack. One step dispatches an expression, resumes a frame, or returns the final value. Budget zero permits no transition. A `budget` result includes its next transition and the currently active demand path. A `cycle` result includes the re-entered cell at both ends of the cycle. Machine steps measure this implementation. Their count depends on the transition rules.

A file, `-e` expression, or UTF-8 input on stdin supplies one program. Exit status 0 means all selected evaluations succeeded, 1 means at least one evaluation stopped with a diagnostic, and 2 means an input or usage error. JSON evaluation diagnostics include `kind`, `message`, `site`, and the active demand path. Source diagnostics are top-level errors.

## Bounds and scope

A run keeps up to 2,000 trace events by default. Set `--trace-limit` to change the prefix length. `omitted_events` counts the remainder, and counters cover the entire run. The default budget is 10,000 steps per strategy. Hard limits are 250,000 steps, 100,000 retained events, 50,000 allocated cells, 4,096 bits per integer, 96 nested source lists and 128 KiB of UTF-8 source. Allocation IDs and rows remain available until the run ends. There is no garbage collection of ledger entries. A large group allocates all members in a single expression transition. Fuel bounds evaluation steps and does not provide a time or memory estimate.

The shared cycle guard detects active recursive demands. Other divergence can exhaust fuel. The language has integer arithmetic, unary functions and recursive bindings. There is no static type inference or proof of observational equivalence. A function-valued result describes its source without comparing captured environments.

## Development evidence

The slot's P11 owner implemented the parser, explicit machine, CLI and fixtures in this directory. All source and example programs are original and distributed under the [MIT license](LICENSE). [The project charter](DESIGN.md) records the learning goal, comparisons and acceptance conditions.

- **V0 · feasibility probe · 2026-12-02 UTC.** A single mutable suspension tested completion and re-entry before the parser existed. One sharing force and two non-sharing forces returned the same sum, and both strategies diagnosed a self-cycle on the first start. Repeat with `python3 evidence/v0_probe.py`. [Raw output](evidence/v0.json)
- **V1 · implementation · 2026-12-02 UTC.** Added lexical recursive groups, delayed application, source-mapped demands, explicit continuations, fuel, probes and exports. The suite checked six CLI fixtures, a 2,000-level recursive result, cycle witnesses, bounded prefix preservation and 100 deterministically generated closed integer expressions against independently constructed expected values under both strategies. [Test run](evidence/v1-tests.txt)
- **Next review target.** Ask an independent reader to reconstruct a demand chain and distinguish reuse, repeated evaluation and re-entry from the saved trace. The scope includes deterministic small-language semantics. The project has no learner-study data or machine-checked proof.

## References

- SICP explains delayed arguments as expressions paired with environments and discusses memoizing their forced values. The diamond exercises that choice using one grammar and observable probes. [SICP §4.2.2](https://sicp.sourceacademy.org/chapters/4.2.2.html)
- Racket documents promises, re-entrant force and a nonmemoizing promise. This language has one shared diagnostic for re-entry across its two teaching strategies. Its language and error semantics are defined above. [Racket delayed evaluation](https://docs.racket-lang.org/reference/Delayed_Evaluation.html)
- Breitner's mechanized development gives a formal treatment of Launchbury-style heap semantics and adequacy. Here lexical capture and heap updates are checked using concrete programs and generated finite cases. [Archive of Formal Proofs](https://isa-afp.org/entries/Launchbury.html)

### Compare work at a source binding

`python3 thunk.py examples/diamond.tl --profile --trace-limit 0` groups all dynamic cells with the same binder name and source location. This exposes repeated work in recursive calls even when the event trace has been discarded. The leaf starts once under sharing and four times under call-by-name. The table orders binders by extra starts observed in the call-by-name run. Check each run’s termination status before interpreting the differences, since a fuel-limited count describes a prefix. The JSON form includes allocations, forces, starts and cache hits for each strategy. [Recorded profile](evidence/binder-profile.txt)

- **V2.** Independent review found that a comment followed by a CR-only newline swallowed the next expression. The reader now handles LF, CRLF and CR consistently for files, stdin and inline sources, preserving line/column locations.
- **V3.** The batch lead implemented cross-strategy binder profiling using full machine counters and added regression coverage for trace-free attribution and newline handling. All 13 tests pass.
