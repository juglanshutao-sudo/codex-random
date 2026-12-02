# Stock Ledger · 有限库存直料下料单

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

A cabinet shop has two window stiles, two rails and two stops to cut from four measured sticks. Which sticks should come off the rack, and how much usable length will go back? Stock Ledger produces a bench sheet and a machine-checkable certificate from an order and named inventory. One job represents a single interchangeable material and cross-section. Everything runs offline on Python 3.10+ using the standard library.

```sh
python ledger.py plan examples/window-frame.json > frame-plan.json
python ledger.py sheet examples/window-frame.json frame-plan.json
python ledger.py verify examples/window-frame.json frame-plan.json
python -m unittest -v test_stock
```

The included [bench sheet](evidence/frame-sheet.txt) draws 3,593 mm across three sticks for 3,500 mm of finished parts. Nine blade passes consume 27 mm. Trim scraps total 9 mm and two remaining tails total 57 mm. The 960 mm stick stays on the rack. [Exported certificate](evidence/frame-plan.json)

## Enter a job

Copy [the frame order](examples/window-frame.json). Each integer is a count of the same measurement tick. For a 3.2 mm kerf, set `unit` to `"0.1 mm"`, `kerf` to 32 and multiply every millimetre length by ten.

| Input | Meaning |
|---|---|
| `stock` | One row per physical board with its unique `id`, raw `length`, `left_trim` and `right_trim`. Identical sticks still need individual IDs. |
| `parts` | One row per finished part label with its `length` and positive `count`. Equal dimensions may carry different labels. |
| Trim | An inclusive material allowance measured from a raw end. A positive trim includes one full kerf. For an already square end, enter zero. Trim from both ends before measuring piece positions. |
| Coordinates | Measured from the **original left end**, even after trimming. For each piece, use its start and end. `next_start` is the first available coordinate after separation. |
| End rule | At an already prepared end the final piece lifts off with zero additional passes. Otherwise each separation requires a full blade width on stock; a partial-width edge shaving is outside this model. A positive kerf may leave exactly zero tail after the last pass. |
| Search scope | Up to 80 physical sticks, 64 part labels and 160 total pieces per order. Empty demand is valid. Defects, grain matching, clamps, safety clearances and pricing are outside the model. Encode end defects as inclusive trim allowances. |

The explicit end rule matters. Two 50 mm pieces on a 103 mm board at 3 mm kerf use one pass. The same job on a 104 mm board leaves a 1 mm sliver at the intended final separation and requires edge shaving. That case is infeasible under the full-width rule. On 106 mm it uses two passes. [Exact-end case](examples/end-match.json) · [Sliver case](examples/short-stock.json)

## Read the search status

The objective is to minimize **raw length drawn from the rack**, then the **number of boards drawn**. A named stick contributes its entire raw length once, even if it goes back with a long remnant. Yield is finished length divided by drawn length. Shops that value large reusable tails differently may prefer a different objective.

The search starts with a best-fit descending placement. It enumerates part-count patterns for each finite board and also explores leaving it untouched. Parts are enumerated in a fixed order because each pattern's feasibility depends only on its total lengths and count. A branch ends if remaining capacity cannot cover demand, or if even perfect packing cannot improve the incumbent. A work unit is one board-state or pattern-prefix visit. `--budget` accepts 0–2,000,000, default 100,000. The greedy pass and finite per-size capacity tables precede this budget. The solver uses only a prefix of equivalent boards and bounds each remaining size against the actual stock still available. The [seven-order comparison](docs/search-study.md) shows the costs and proof outcomes.

| Status | Meaning |
|---|---|
| `optimal` | A complete cut sheet with a proven minimum objective under the stated rules. |
| `feasible` | A full cut sheet; the budget ended before a minimum was established. |
| `infeasible` | Full search has ruled out filling this order from the supplied inventory. |
| `unknown` | The budget ended without a full cut sheet. Increasing it may find one. |

The planner writes a JSON result and exits 0 for each of these four outcomes. Input and verification errors exit 2. Inspect `search.status` for planning decisions. Use `--budget 0` on the two end examples to see `feasible` and `unknown`. With sufficient budget the sliver case is `infeasible`.

The verifier binds the result to the input fingerprint, replays each piece against the original board and requested label, validates every quantity and reconciles material to the last tick. It also reproduces the deterministic search and checks its recorded work, status and objective. Verification cost can approach solving cost. Supply `--replay-limit N` to decline certificates claiming an excessive work allowance. Certificate format 3 identifies the current search. This release also replays formats 1 and 2 with their original search rules.

[Workflow evidence and references](docs/references.md) · [Iterations, checks and remaining limitations](docs/history.md)
