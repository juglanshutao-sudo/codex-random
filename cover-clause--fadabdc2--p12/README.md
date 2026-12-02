# Cover Clause · exact SOP minimization

Which terms are forced, where can two optimum answers disagree, and how do you know a cheaper answer is impossible? Cover Clause prices two-level sum-of-products covers of a single Boolean output. The CLI prints the prime chart, minimum cost, exact number of distinct minimum covers, up to two witnesses and their truth tables. Its separate proof checker independently enumerates the cubes and checks the producer's optimality certificate against the original input.

## Try the bridge

Requires Python 3.10+ and its standard library. Tested on CPython 3.12.14. Run in this directory.

```sh
python3 -B cover_clause.py solve examples/bridge.json --proof /tmp/bridge-proof.json
python3 -B cover_clause.py check examples/bridge.json /tmp/bridge-proof.json
python3 -B cover_clause.py solve examples/repriced.json
python3 -B cover_clause.py compare examples/bridge.json '["--"]'
python3 -B verify.py
```

The bridge requires 00 to be true, 11 to be false and leaves 01 and 10 free. At unit costs, the result starts with these lines.

```text
Minimum cost 2  |  2 optimal cover(s)
  W1  ~A   ["0-"]
  W2  ~B   ["-0"]
```

At 01, ~A is true and ~B is false. Both satisfy the specification. The repriced fixture charges 3 for the negative A literal and leaves ~B as the sole cheapest choice. The proposed constant one in the compare command yields a counterexample at minterm 3 (11). Exit codes are 0 for success/equivalence, 1 for a care-row counterexample and 2 for invalid input, I/O or a rejected proof. An equivalence check alone makes no claim about cost.

## Define a function

```json
{
  "variables": ["A", "B"],
  "on": [0],
  "dc": [1, 2],
  "term_cost": 1,
  "literal_costs": {"A": [3, 1]}
}
```

List 1–4 distinct ASCII variable names in most-significant-bit-first order. The ON list is required. Optional DC minterms may evaluate to either value. Remaining rows are OFF. Both lists contain distinct integers from 0 to 2ⁿ−1 and must be disjoint. Each term costs its base plus the sum of its literals' weights. For each named variable, supply [negative, positive] weights. All costs default to one and range from 1 to 1,000,000. This objective prices the sum of all term and literal charges directly. It models a declared classroom cost, independent of a physical gate library.

The minus sign inside a cube omits a variable. Cubes in a JSON array are ORed together. The empty cover represents constant zero at cost zero. An all-dash cube represents one at the base term cost. The output `&` binds more tightly than `|`. A star in a chart cell identifies the sole prime covering that ON row. A dot is a missing intersection. Minterms and truth table columns follow the declared variable order.

## Replay the four-variable example

```sh
python3 -B cover_clause.py check examples/sopform.json evidence/sopform.proof.json
python3 -B cover_clause.py solve examples/sopform.json
```

For the documented SymPy input, the prime `--11` is forced by rows 11 and 15. Either `00--` or `0--1` can supply row 1. The two cost-6 results choose different values on DC rows. See the [captured chart and truth table](evidence/sopform.txt), [checkable certificate](evidence/sopform.proof.json) and [proof format and argument](docs/proof.md).

## Which primes occur in every optimum?

`profile` prints an exact numerator for every prime. The denominator counts distinct minimum-price prime subsets. Supply a problem alone to solve it, or pass an existing certificate to replay it. Both paths check the proof against the specified problem.

```sh
python3 -B cover_clause.py profile examples/four-covers.json
python3 -B cover_clause.py profile examples/sopform.json evidence/sopform.proof.json
```

The four-cover example has optimum cost 15. Its seven primes illustrate four roles.

| Prime | Fraction | Interpretation |
| --- | --- | --- |
| `-111` | 4/4 | **Row-essential.** It is the only prime that covers ON minterm 15. Every feasible cover made of primes includes it, at any permitted prices. |
| `0-1-` | 4/4 | **Cost-forced.** Its rows 2 and 7 have other candidates. Omitting it leaves `-111` covering 7 and requires the cost-4 term `-010` for row 2. The cheapest cover without it costs 16. |
| `-001`, `-100`, `00-1`, `01-0` | 2/4 each | **Alternative.** Each occurs in some optimum covers. For row 1, choose between `-001` and `00-1`. The choice for row 4 is independent. |
| `-010` | 0/4 | **Unused.** It is a valid prime, but every cheapest cover buys the less expensive `0-1-` for row 2. |

The two printed witnesses both contain `00-1`; the complete profile shows it occurs in only half the optima. For a second exercise, run `profile` on the bridge and repriced inputs to see two interchangeable primes become one cost-forced and one unused prime. [Full profile](evidence/four-covers-profile.txt) · [Input](examples/four-covers.json) · [Certificate](evidence/four-covers.proof.json)

## Scope and provenance

The bound of four inputs makes exhaustive independent reconstruction at most 81 ternary cubes and 16 assignments. Within that bound the algorithm counts every minimum subset once. It prints two witnesses when there are multiple solutions. Product reordering and duplicate terms do not create new optimum covers. Circuit factoring, shared multi-output terms, arbitrary expression parsing and technology mapping are outside the model.

The three primary sources, observations and design decisions are in [the charter](docs/charter.md). The four-variable minterm indices in examples/sopform.json are factual values from the [SymPy SOPform documentation](https://docs.sympy.org/latest/modules/logic.html#sympy.logic.boolalg.SOPform). SymPy uses a three-clause BSD license. This project imports no SymPy code or documentation text. The bridge and repriced inputs, implementation, tests and proof artifacts were authored for this project. The project uses standard Python and original scripts with web inspection of the cited primary references. No third-party runtime, model, binary or artwork is bundled. See [the stage record](docs/stages.md) and [V3 acceptance log](evidence/acceptance-v3.txt).

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
