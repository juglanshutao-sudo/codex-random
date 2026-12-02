# 配料缺口台 · Kit Shortfall

Determine how many complete assemblies fit on the bench today. Feed this offline CLI an approved, flat BOM and free stock by bin. It returns an actionable pick list for the maximum build and a checkable inventory bottleneck for one additional kit.

## Bench workflow

1. Select one build variant. Group interchangeable placements into named requirements with integer quantities per finished assembly. Enter the exact approved SKU labels for each group, including its primary SKU. Engineering owns these approvals.
2. Count free, usable pieces in each bin after reservations. Enter one available count per bin/SKU pair. A missing SKU counts as zero. A bin can contain several distinct SKUs. Match labels exactly, including case.
3. Copy and edit `examples/workbench.json`. Run the commands below from this directory with Python 3.12, standard library only. A hyphen as the snapshot argument reads JSON from stdin.
4. Use `complete_kits` as the batch size. Pick the specified `quantity` from each bin for its designated BOM line. Review `next_kit_shortage` to see which requirement lines together lack interchangeable stock. Recount or adjust the snapshot and rerun before booking stock in your inventory system.

```sh
python kit.py examples/workbench.json > /tmp/p08-plan.json
python audit.py examples/workbench.json /tmp/p08-plan.json
python verify.py
python kit.py --help
python kit.py examples/invalid.json    # expected exit 2, duplicate bin/SKU pair
```

The example builds **two** kits. Pick three J-B links from Cart and one from Reel for Input link. Pick two J-A links from Blue drawer for Test link. For Washer, take two each from Tray 1 and Tray 2. The third kit would bring total link demand to nine, against six eligible links in stock. Additional washers cannot close that deficit. The witness uses the original snapshot for the full three-kit target. Its partial assignment is mathematical evidence for that target, separate from the physical two-kit pick list. A deficit counts missing units across a set. The particular SKU mix purchased still has to satisfy line approvals.

## Plan stock additions for one more kit

The optional `--replenish` flag calculates the fewest individual pieces that would let you build one additional kit. All approved SKUs are assumed obtainable in arbitrary quantities and each piece counts equally. The reported mix is one deterministic optimum. Prices, pack sizes, supplier caps and delivery times are outside this calculation. It operates on the snapshot without placing orders or changing inventory.

```sh
python kit.py --replenish examples/xy.json > /tmp/p08-xy-plan.json
python audit.py --require-replenishment examples/xy.json /tmp/p08-xy-plan.json
```

In the X/Y example, one kit is available today. Two kits require one additional X and one additional Y. Adding two X would leave the Y-only line short. Read `replenishment.add_by_sku` for the quantities. After the extra pieces arrive, `next_pick_list` is a **replacement pick list for the full next batch**, calculated before any current picks are consumed. Its `receiving_bin` is hypothetical and uses a label distinct from all original bins. For pieces already consumed, update the snapshot and run a fresh plan. View the full [example plan](evidence/xy-restock.json).

**Why the number is minimal.** The next-target partial flow uses the maximum possible original stock. Each missing slot can be filled with one new approved piece, choosing the first approved SKU in sorted order for that line. Each new unit can close at most one unit of the certified cut deficit. The audit recomputes that lower bound, checks the total additions, and validates every full-target pick against original bins plus the hypothetical receipt. Auditing with `--require-replenishment` also detects a report from which the optional plan was removed.

## Data contract

Top-level fields are `requirements` and `stock`, both arrays. Each requirement has a unique `line`, a positive integer `per_kit`, and a nonempty list `approved` of distinct SKU labels. Stock rows have `bin`, `sku`, and nonnegative integer `available`. Labels are printable strings with no leading or trailing whitespace. Unknown fields, duplicate JSON keys, fractional counts, booleans and empty BOMs are errors. Empty stock is valid. Successful computation or audit exits 0. Input and certificate errors exit 2 with a diagnostic on stderr.

## How the certificate works

For a candidate batch size, connect the source to each line with its full demand, each line to approved SKUs with capacity greater than total demand, and each SKU to the sink with its total free stock. Integer augmentations along shortest residual paths permit earlier assignments to be rerouted. Binary search finds the last batch size whose flow fills every line. Per-line standalone stock bounds the search. Sorted identifiers stabilize equivalent choices, including bin splits.

At the first failing size, let R be source-reachable lines. Every approved SKU for R is reachable because an approval edge cannot saturate. The finite cut therefore costs the demand of lines outside R plus all available stock approved for R. A feasible partial flow attaining this cut proves its minimum capacity. The independent auditor checks that equality, every approval, all totals and per-bin conservation, without rerunning the optimizer. A feasible maximum and infeasible successor establish optimality by monotonicity.

## Evidence of need and comparison

Inspected 2026-12-01. These published workflows establish that BOM variants, substitute eligibility, stock allocations and batch quantities matter. Our inference is that a workshop may want to calculate a batch size from its export before reserving anything. We have no measured workshop adoption or time savings.

| Reference and observation | Scope relative to this tool |
| --- | --- |
| [InvenTree build allocation](https://docs.inventree.org/en/stable/manufacturing/allocate/) documents splitting a line between multiple stock items, BOM-specified substitutes, and stock deduction when a build completes. | Use InvenTree to maintain build reservations. This calculator checks hypothetical capacity and emits an independently verifiable bottleneck. |
| [KiCost](https://github.com/hildogjr/KiCost) describes updating distributor prices when the board quantity changes and showing distributor inventory. Its README identifies the MIT license. | KiCost answers a procurement-cost question. This tool uses available workshop bins and makes no price estimate. |
| [KiBoM](https://github.com/SchrodingersGat/KiBoM) documents variant-specific fitted components via its variant option. Its README identifies the MIT license. | Use an upstream BOM exporter to select fitted lines. This tool consumes a manually mapped flat parts list and returns bin quantities. |

Sources were inspected as references. All examples, implementation and tests here are original, with fictional part IDs and quantities. No comparator assets, text or implementation are distributed. The comparator observations describe the cited pages and do not establish the absence of other product features.

## Stages and checks

| Stage | Goal, change and observation | Remaining issue |
| --- | --- | --- |
| V0 | Pre-specify a greedy trap and enumerate assignments with `python evidence/v0.py`. First-fit stopped after one line. Exhaustive assignment filled both with Y then X. Two kits needed four pieces against two. See `evidence/V0.md` and `evidence/v0.txt`. | Two-line case alone cannot verify a general allocator. |
| V1 | Implement flow, sorted bin picks, min-cut extraction and independent certificate audit. `python verify.py` reproduced the CLI demo and V0 evidence, checked 576 two-line instances against exhaustive individual assignments and exercised invalid inputs and damaged witnesses. Full demo and raw results are in `evidence/workbench.json` and `evidence/v1.txt`. | Exhaustive enumeration covers small graphs. Large dense BOM throughput and operator usability have not been benchmarked. |
| V2 | Adopted the [independent V1 practice review](reviews/v1-practice.md) as repeatable regressions. A seeded 36-case sample checks every nonempty subset of 3–6 lines using its approved-stock union; all capacity bounds agreed and all 36 altered deficits were rejected. Run `python review_regressions.py`. [Raw run](evidence/v2.txt) | An aggregate missing-unit count alone did not identify the feasible X/Y mix. |
| V3 | Addressed P08-01 with a minimum-unit SKU proposal, full next-batch pick list and an independent certificate check. For 576 two-line snapshots, enumeration of all additions in ascending unit count independently reproduced the minimum. The reviewer’s X/Y case produced one of each; altered mix, overlapping bin, extra/missing picks and absent plan all failed validation. Run `python verify.py`. [Raw run](evidence/v3.txt) | Supplier availability and nonuniform costs can change the preferred mix. Real-workshop usability remains unmeasured. |


The model assumes divisible lots of individually counted parts, a single flat assembly variant, one-for-one SKU substitution per slot, simultaneous access to all bins, and a current stock snapshot. Serial tracking, setup costs, cut-to-length material, preferred substitute ordering, transaction locking, multi-stage assembly, partial kit priorities and walking-route optimization are outside the model. Among many valid allocations the tie-break is reproducible, without claiming purchasing or travel efficiency.
