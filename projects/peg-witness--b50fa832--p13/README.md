# PEG Revision Witness · 语法分岔点

Which short input first changes when you edit a grammar? Give this offline command-line tool two small PEG files and an alphabet. It checks entire-input recognition in both directions and the selected named parse trees. You get one shortest regression case per observed kind and a record of exactly which lengths were exhausted.

## Try a grammar edit

Python 3.10+ and its standard library are sufficient. The verification below ran on CPython 3.12.14. Run from this directory.

```sh
python3 -B witness.py compare examples/query.old.peg examples/query.new.peg \
  --alphabet 'ab=<' --max-length 5 --public Query,Name,Bare,Less,Equal \
  --json query.report.json --cases query.cases.json
python3 -B witness.py inspect examples/query.old.peg examples/query.new.peg 'a<a' \
  --public Query,Name,Bare,Less,Equal
python3 -B witness.py replay examples/query.old.peg examples/query.new.peg query.cases.json
python3 -B -m unittest -v
```

The original fixture is a query box with bare names, equality and less-than comparisons. Its revision adds single-character equality and a named wrapper for bare identifiers. An ordering mistake in the revision also hides the less-than rule.

| Observed change | Shortest input | Why it matters |
|---|---|---|
| Added | `a=a` | The new equality operator consumes the entire query. |
| Removed | `a<a` | The new bare-name arm succeeds on the initial `a` and commits. The unconsumed comparison prevents a full match. |
| Tree | `a` | Both accept. The old path is Query → Name. The new path is Query → Bare → Name. |

In the included run, all 1,365 strings of length 0 through 5 were checked. The counts were 68 added, 68 removed and 62 with different public trees. All 21 shorter strings were checked before each length-three witness. Inspect prints consumed spans, public tree nodes and a trace of named calls and committed choices. For the removed input, the old start rule consumed [0,3) and the new one consumed [0,1). Replay checks both grammar files against the saved recognition and accepted-tree expectations. To catch a broken fix, edit the revised grammar and rerun replay.

The complete run and machine-readable replay suite are included. [Human output](evidence/query-output.txt) · [Search report](evidence/query-report.json) · [Cases](examples/query.cases.json) · [Removed witness trace](evidence/inspect-less.txt)

## Grammar file format

Use UTF-8 and one rule per physical line. A rule looks like `Name <- expression`. Rule names are ASCII identifiers. A `#` starts a comment outside a quoted literal. The first rule in each file is its start symbol unless you give both parsers a common `--start Name`.

| Form | Meaning |
|---|---|
| `"text"`, `""` | Exact JSON double-quoted literal, including the empty string. Standard JSON escapes work. |
| `.`, `Name` | Any one Unicode code point, or a named rule call. |
| `(expr)` | Grouping. |
| `expr?`, `expr*`, `expr+` | Optional, greedy zero-or-more, greedy one-or-more. |
| `&expr`, `!expr` | Positive and negative lookahead. Neither consumes input or contributes captures. |
| `a b`, `a / b` | Sequence and ordered choice. A failed arm restarts at its entry position. A successful arm commits even when the enclosing sequence or end check subsequently fails. |

Binding order from strongest to weakest is postfix, predicate, sequence, choice. Parenthesize chained predicates. Write spaces and token separators as literals when the input requires them. There are no built-in character classes, lexer, implicit whitespace or semantic actions. Right recursion after guaranteed consumption works. A fixed-point nullable analysis and zero-consumption call graph reject direct/indirect left recursion and potentially empty repetitions, including inside unused rules. Predicate reachability is conservative. Algebraically unreachable branches can therefore trigger rejection.

## Public trees and diagnostics

The default exposes every rule in the union of the two grammars. To check an API contract, select stable names with `--public Query,Name`. Excluding an internal rule promotes its visible descendants in order. A selected name may exist on just one side. Set `--public ''` for recognition alone. Tree equality uses rule names, code-point spans and ordered nesting, including empty captures. Only fully accepted inputs are eligible for tree differences. A successful prefix is a rejected input with inspectable consumed spans. A failed start rule has no committed span. Its farthest attempted check can reflect failed alternatives, predicates or a repetition terminator. It is debugging evidence from speculative evaluation.

## Search coverage and limits

Candidates start with the empty string, then increase by code-point length. At a fixed length the order is lexicographic over the sorted distinct alphabet. For each class, the first encountered input is shortest in that alphabet and breaks ties lexicographically. Its rank counts from one. The report records all shorter candidates plus earlier candidates of the same length. `complete_through` is the last fully checked length, or -1 if even the empty input was unchecked. A missing witness only describes the candidates actually checked. A different alphabet or larger bound can expose further changes.

```sh
python3 -B witness.py compare examples/assignment.old.peg examples/assignment.new.peg \
  --alphabet 'x=' --max-length 4
python3 -B witness.py compare examples/query.old.peg examples/query.new.peg \
  --alphabet 'ab=<' --max-length 8 --budget 300 --seconds 2 --json limited.json
```

Alphabet size is 1–64 distinct Unicode code points. Length is 0–64. Budget defaults to 100,000 candidates and cannot exceed 100,000. Time uses a monotonic clock, checked between candidates. Ctrl-C during enumeration writes the requested partial report after the current candidate. Per-grammar limits are 100,000 source code points, 128 rules, 32 grouping levels and 4,096 visible tree nodes per evaluated result. The interpreter memoizes rule and input-position pairs for each grammar and candidate. An interpreter-depth or tree-size limit leaves that candidate unchecked. Inspect displays up to 512 trace events and a truncation marker. Memory use depends on captures and grammar shape.

Compare exits 0 when the range is complete, 3 after a budget/time/cancellation/resource cutoff, and 2 for input/output errors. Finding a change is a successful search. Replay exits 1 for an expectation mismatch. Output files are replaced individually after complete serialization. A report includes source-file SHA-256 digests. Replay deliberately accepts edited grammars so a saved suite can check a later revision.

## Evidence and provenance

The two local grammar pairs and their sample inputs are hand-authored fixtures. The query pair exercises three changes in a single revision. The assignment pair illustrates a documented real maintenance failure mode. CPython's published grammar places assignments before ordinary expressions to preserve assignment parsing. The toy pair uses a tiny independent syntax and can be reproduced without CPython internals. [Python grammar reference](https://docs.python.org/3/reference/grammar.html)

The pest book explains ordered choice and eager repetition, which informed the commitment and greediness tests. Ohm's interactive editor and single-input matching workflow informed the inspect command. Madhavan, Mayer, Gulwani and Kuncak study counterexamples and equivalence proofs for context-free grammars. This project checks a finite character domain under PEG semantics and compares a chosen public tree contract. [pest PEG guide](https://pest.rs/book/grammars/peg.html) · [Ohm introduction](https://ohmjs.org/docs/intro) · [Automating Grammar Comparison, OOPSLA 2015](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/12/oopsla15-edu.pdf)

The implementation, grammar fixtures and search results were authored for this project. The linked references retain their respective rights. No source document, third-party grammar, library or executable is vendored. The only runtime dependency is Python. [Python license](https://docs.python.org/3/license.html) · [Iteration log](ITERATIONS.md) · [Test run](evidence/v1-tests.txt)
