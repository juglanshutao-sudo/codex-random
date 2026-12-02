# Mix Ticket · 分段面团称量单

A microbakery can turn a total-flour formula and a piece order into two printable weigh-out tickets. Each line is a multiple of the chosen scale increment. The final ticket calls for the preferment once and shows the weight of fresh additions separately.

## Run a batch

Python 3.12.14 was used for verification. No installation, network connection, or third-party packages are required. From this directory:

```sh
python mix_ticket.py examples/country.json --pieces 4 --piece-g 430
python mix_ticket.py examples/rye.json --pieces 13 --piece-g 93.7 --scale-g 0.5
python mix_ticket.py examples/rye.json --pieces 13 --piece-g 93.7 --scale-g 0.5 --stage preferment > build.txt
python mix_ticket.py examples/rye.json --pieces 13 --piece-g 93.7 --scale-g 0.5 --stage final > mix.txt
python mix_ticket.py examples/rye.json --pieces 13 --piece-g 93.7 --scale-g 0.5 --json > audit.json
python mix_ticket.py --help
```

1. Copy an example and edit its ingredient names and percentages. All percentages use total flour mass as their denominator except preferment hydration, which uses flour in the preferment. Flour blend shares must sum to 100. Flour in the preferment follows the overall blend. All additions go into the final bowl. Use an empty additions object for flour/water dough. For direct dough, set preferment flour share to zero.
2. Enter unbaked piece mass, order count and scale increment, all weights in grams. Read the batch difference, realized hydration and any warnings before issuing the sheets. Every positive formula line must receive a scale unit. If the available units cannot cover those lines within the allowed rounding bounds, a diagnostic gives the minimum and the available count. Invalid recipes return exit code 2 and a diagnostic on stderr.
3. Print the stage files. The preferment sheet lists all flour and water represented in that build. If using a seed, deduct its known flour and water from the respective lines and include its mass in the completed build. Unequal seed and build flour blends require component-by-component accounting. The tool does not calculate a seed feeding ratio.
4. At final mixing, weigh the fresh additions and transfer the whole preferment. Divide the dough. The rye order requests 1,218.1 g; its nearest attainable total is 1,218 g. The ticket records 250 g built plus 968 g fresh and 73.055% realized hydration. The final ticket divides the full batch into eight 93.5 g rolls and five 94 g rolls.

## Calculation and audit

For target mass T, hydration H and addition percentages A, total flour F = 100T/(100 + H + ΣA). Prefermented flour is the requested fraction of F. Multiply it by preferment hydration to obtain build water and subtract both build components from the overall formula for final additions. A build requiring more than the available water is rejected.

All operations use exact rational arithmetic. Each stage/ingredient mass is divided by the scale increment. For quota q, its minimum L is floor(q), raised to 1 for a positive sub-unit quota. Its maximum U is ceil(q). Round the total number of units to nearest, ties upward, giving budget B. A row-feasible ticket exists exactly when ΣL ≤ B ≤ ΣU: these integer intervals include every total between their endpoints. The upper bound always holds for this rounding policy. The diagnostic minimum applies to the current quotas. A new batch size changes the quotas.

Start with L and give one unit each to the largest fractional remainders among rows still below U until the budget is used. Incrementing a candidate changes its absolute error by 1 − 2·fractional_remainder in scale units, so this ordering minimizes the summed absolute deviation under the line-preservation constraint. Ties follow recipe order, with preferment rows first. The allocation preserves every feasible representable batch target; off-grid totals differ by at most half an increment. Individual flour shares, stage totals and hydration can move. Both achieved build hydration and achieved whole-batch hydration are reported. For division, floor(B/count) sets the lighter piece size in units and B modulo count sets the number of one-unit-heavier pieces. This produces positive pieces at most one increment apart; B below count is an error. The displayed deltas and hydration use three decimals; exact JSON quantities are decimal strings or integer ratios such as `"101/3"`.

## Need and comparisons

Source pages inspected on 2026-12-01. The evidence shows bakers' formula and stage-calculation workflows. Whether the tickets reduce labor or weighing errors is an inference awaiting a bakery trial.

| Source and observed workflow | Gap or difference relative to this tool |
|---|---|
| [King Arthur Baking, Baker’s Percentage](https://www.kingarthurbaking.com/pro/reference/bakers-percentage) teaches percentage calculations and scaling. | Mix Ticket applies the formula to a count, piece weight and batch-wide scale increment. |
| [Sacramento Sourdough, 2023-11-07](https://www.sacramento-sourdough.com/bakers-percentages-calculator/) lists flour and water in levain and separate main-dough amounts. | Its displayed workflow starts with ingredient weights. Mix Ticket generates those weights from a production target. |
| [CookBank](https://cookbank.app/bakers-percentage) supports multiple preferments, seed build inputs and target-dough scaling. | Mix Ticket models one preferment and exposes integer scale units and signed rounding deltas for each stage line. |
| [Solved Bread Calculator, updated 2026-10-01](https://solved.tools/tools/bread-calculator) provides flour-based ingredient masses and a per-loaf breakdown. | Mix Ticket separates the transfer from fresh additions and audits achieved hydration after rounding. |

Original Python implementation and synthetic example formulas were authored for this project. Third-party pages are informational references; no third-party code, recipe, dataset or art is bundled.

## Validation and limitations

```sh
python evidence/probe.py
python verify.py
```

| Stage | Goal and change | Result | Remaining issue |
|---|---|---|---|
| V0 | [Predeclared](evidence/v0-plan.md) a rounding counterexample and a known stage split. Executed the isolated probe. | [Raw output](evidence/v0.txt). Independent rounding produced 6 g for a 5 g order. Balanced allocation gave 5 g. Golden split gave 400 g plus 1,320 g. | A probe covered neither real inputs nor off-grid tickets. |
| V1 | Added the file-to-ticket CLI, flour blend, fresh additions, exact audit, printable stages and error diagnostics. | [Raw validation](evidence/v1.txt), [printed rye example](evidence/rye-ticket.txt). Verified golden formula through CLI, two stage sheets, malformed inputs, 300 seeded invariants and 80 exhaustive allocation comparisons. | Dry additions and explicit water only; hydration excludes moisture in milk, eggs and inclusions. |

## Independent review and revision

The independent V1 review of snapshot `974b65ccf6c8fa0cb21f66c2400716c6a72a5076` raised P06-01. At 8 g on a 1 g scale, the [review fixture](examples/coarse.json) previously produced a water-only 1 g build. The [before ticket](evidence/v1-coarse.txt) reproduces that failure.

| Stage | Change and achieved result | Evidence and remaining limitation |
|---|---|---|
| V2 · P06-01 | Protected every positive ingredient/stage line. The repaired 8 g ticket gives 1/1 g in the build, 3/3 g fresh, total 8 g. The build achieves 100% hydration versus 150% requested; overall hydration remains 100%. Its total absolute line error is 2 g versus the previous 1.6 g. At 3 g, four positive lines exceed the three units available, so the CLI returns code 2 with no ticket. | [Text](evidence/v2-coarse.txt), [exact audit](evidence/v2-coarse.json). Very small additions may require a finer scale. |
| V3 · division workflow | Added one- or two-weight piece counts to the final ticket and JSON. Every seeded accepted order conserved both count and mass on the scale grid. The 13-roll order uses all 1,218 g. | [Rye ticket](evidence/rye-ticket.txt), [verification](evidence/v3.txt). Operators with declared per-piece tolerances must check the two printed sizes. |

Run `python mix_ticket.py examples/coarse.json --pieces 1 --piece-g 8` to inspect the repair. Change 8 to 3 to reproduce the infeasible order. Run `python verify.py` for the independent enumeration of positive floor/ceiling allocations, infeasible cases and piece-group invariants.

The mass balance assumes complete transfer with no bowl loss, evaporation or baked-yield adjustment. It does not estimate fermentation timing. A finer scale may be necessary for small quantities. One global scale increment applies throughout the batch. Formula input accepts ordinary nonnegative decimals with up to eight fractional digits and twelve integer digits.
