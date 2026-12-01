# Lineage Type

Check the principal type of a small ML expression. Use it as a reference when bringing up a compiler's lambda, application, or nonrecursive let rules. The CLI takes one expression per invocation. It infers types without executing the program.

## Run

Python 3.10 or later with its standard library is sufficient. From this directory run

```sh
python3 lineage.py examples/composition.lin
# (Int, Bool)

python3 lineage.py -e 'let id = fun x -> x in id id'
# 'a -> 'a

python3 lineage.py examples/capture-error.lin
# examples/capture-error.lin:4:20: type-mismatch: argument requires Bool, found Int
#   (succ alias, not alias)
#                    ^^^^^

python3 lineage.py < examples/principal.lin
# 'a -> ('a, 'a)
```

Pass a UTF-8 file, use `-e`, or pipe source through stdin. Types go to stdout. Diagnostics include a 1-based line and character column, the offending source line and a caret on stderr. Exit codes are 0 for an inferred type, 1 for a language diagnostic and 2 for an input or invocation error.

## Language

```text
expression ::= "let" name "=" expression "in" expression
             | "fun" name "->" expression
             | "if" expression "then" expression "else" expression
             | atom {atom}
atom       ::= name | natural | "true" | "false"
             | "(" expression ")" | "(" expression "," expression ")"
```

Application associates to the left. Arrows in printed types associate to the right. Parenthesize a function literal, conditional or let used as an argument. Identifiers start with an ASCII letter or underscore, followed by letters, digits or underscores. Keywords are reserved. A hash begins a comment to the end of the line. Shadowing includes the four builtins.

| Builtin | Type |
| --- | --- |
| `succ` | `Int -> Int` |
| `not` | `Bool -> Bool` |
| `fst` | `('a, 'b) -> 'a` |
| `snd` | `('a, 'b) -> 'b` |

## Compare your implementation

1. Reduce the suspect program to a closed expression in the grammar above. Parenthesize pairs to compare two uses in the same lexical scope.
2. Run it through both checkers. Compare how type variables repeat in the result. The printer assigns names on first occurrence. Each free variable in the top-level result is implicitly universally quantified.
3. Try replacing a let-bound identity with a lambda parameter. In `let f = fun x -> x in (f 0, f true)`, each occurrence receives a fresh instance. In `fun f -> (f 0, f true)`, both calls constrain one parameter, and the second argument gets the error.
4. Use `examples/principal.lin` and `examples/capture-error.lin` to check the subtler case where a local function captures one variable but may generalize another.

## How the checker works

Each invocation creates a fresh type graph. Unification links a type variable to its resolved target after checking that the target cannot reach it. Pairs and arrows decompose into child constraints. At a let, the checker subtracts the free variables of the surrounding environment from those of the definition. It stores the result as a scheme. At lookup it freshens exactly the scheme's quantified variables and preserves pointers to variables captured from outer bindings. A lambda binds a scheme with an empty quantifier set.

The language covers pure rank-one terms and nonrecursive bindings. The checker reports the first diagnostic. Large inputs can hit Python's recursion limit. Printing caps the expanded type at 8,192 nodes. Environment scans at nested lets can cost quadratic time in program size.

## Verify

```sh
python3 -m unittest discover -s tests -v
python3 evidence/v0_probe.py
sha256sum -c evidence/V0.sha256
sha256sum -c evidence/V1.sha256
```

The suite checks Damas and Milner's polymorphic self-application, a reported implementation bug involving captured variables, input channel behavior, precise error spans and generated terms against independently constructed ground types. See [research](RESEARCH.md) for references and [stage evidence](STAGES.md) for reproduction details.
