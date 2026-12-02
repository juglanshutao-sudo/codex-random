# Proof Loom · 序列推演机

Does a conclusion follow on every assignment? Give Proof Loom a classical propositional formula. It produces either a cut-free sequent proof or a complete assignment that makes the formula false. A second program checks the result. Python 3.10+ and its standard library suffice.

## Try a pair of arguments

```sh
python -B loom.py solve '((p -> q) & p) -> q' --tree -o detachment.json
python -B loom.py check detachment.json --formula '((p → q) ∧ p) → q'
python -B loom.py check examples/converse.json --tree
python -B -m unittest -v
```

The first argument is modus ponens. The third command opens a saved certificate for the tempting converse `((p -> q) & q) -> p` and returns `p = false, q = true`. With those values the implication and its consequent are both true while its antecedent is false.

## Reading a proof

In `a, b ⊢ c, d`, assuming both left formulas requires at least one of the right formulas to hold. The first line is the goal. Hierarchical addresses such as `1.1.2` identify the second premise of node `1.1`. Each line lists its rule, current sequent and principal formula in brackets. The final letter of a rule names the side where it acts. Identity closes a branch when some formula appears on both sides. Read a finished tree upward from its identity leaves to derive the goal. [Saved proof and countermodel transcript](examples/session.txt)

Use ASCII identifiers such as `rain_today` and `door2`. Write `!` or `~` for negation, `&` for conjunction, `|` for disjunction, and `->` for material implication. The Unicode equivalents ¬ ∧ ∨ → work too. Precedence decreases in that order. Implication associates to the right, conjunction and disjunction to the left. Parenthesize when in doubt. Encode premises as a conjunction in the antecedent.

## Inspect one inference or one assignment

```sh
python -B loom.py explain examples/detachment.json --at 1.1.1
python -B loom.py explain examples/converse.json
python -B loom.py explain examples/converse.json --at 1.1
```

The first command isolates the implication-left step. The lesson shows its two obligations and explains why they both matter. For a countermodel, the lesson evaluates each subexpression from the atoms upward. The final command selects the antecedent of the converse. Its value is true while the complete goal is false. The whole certificate is checked before any explanation is printed, including branches outside the requested step. [Actual lesson output](examples/lessons.txt)

中文速读：左侧逗号隔开的条件必须同时成立，右侧结论至少有一个成立，才满足当前序列。用 `solve` 生成证明或反例，用 `check --formula` 按原题复核证书。用 `explain --at 1.1.1` 查看某一步的前提和推理依据。反例解说会列出每个子式的真假，可直接看出哪一步使原论证失败。

## What the checker trusts

JSON records the original formula, certificate kind, and a tree or assignment. A tree node contains its rule name, principal formula in canonical ASCII, and its ordered premises. The independent checker reconstructs each sequent from the original goal and its own declarative rule table. It checks identities, principal formulas, branch order and arity. Countermodels are checked by direct Boolean evaluation after exact variable coverage and type checks. Syntax parsing and canonical display are shared by checker and prover. Use `check --formula` when the certificate came from someone else to bind the replay to your intended goal.

`solve` and `check` exit 0 for either verified outcome and 2 for invalid input or an exceeded limit. Formula input is limited to 120 tokens and 4096 characters, search and replay to 20,000 nodes, and certificate files to 8 MiB. Proof search can grow exponentially. The logic has propositional atoms and four connectives. [Design references](docs/references.md) · [Development and verification](docs/iterations.md)

All source and example files were written for this project and are distributed under the MIT license.

[独立审查、反例与复验记录](docs/independent-review/README.md)
