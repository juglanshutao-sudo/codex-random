# Settle Sheet

Four travelers share a cabin. Two people cover the deposit, a vendor sends credits to different cards, and one traveler has already repaid a friend. Settle Sheet turns those records into a statement for each traveler and a list of remaining payments. A second implementation checks the saved report against the original ledger.

## Try it

Use Python 3.10 or newer from this directory. The CLI runs offline using the standard library.

```sh
python settle.py settle examples/cabin.json --out my-report.json
python settle.py statement examples/cabin.json bo
python settle.py verify examples/cabin.json my-report.json
python -m unittest discover -s tests -v
```

The cabin example leaves Ada due $143.15 and Dee due $3.65. Bo owes $65.55 and Cai owes $81.25. The [saved report](evidence/cabin.report.json) gives every charge and credit in minor units. [Bo’s statement](evidence/bo-statement.txt) follows his share from the deposit to the second refund. To record a suggested payment after it actually happens, append a payment event with a fresh ID, then run the count again. Each output filename must be new.

## Write a ledger

Copy [the cabin ledger](examples/cabin.json). Choose one currency per file using a three-letter uppercase code and set its fractional precision explicitly with `digits` (0 through 3). Money is a positive decimal string in major units, such as `"12.30"`. Minor units appear as integers in the JSON report. Keep event IDs unique, use printable notes and give each person a stable alphanumeric ID (hyphens and underscores are also allowed after the first character).

| Event | Fields in addition to id, type and note | Effect |
|---|---|---|
| expense | paid maps members to amounts; weights maps beneficiaries to positive whole shares | Each payer receives credit for cash advanced. Each beneficiary bears their rounded share of the sum. |
| refund | expense references an earlier expense; received maps recipients to the amounts the vendor returned | Cash recipients owe the group. Prior beneficiaries recover a fraction of what they actually bore. Combined refunds cannot exceed the charge. |
| payment | from, to, amount | A completed payment improves the sender’s balance and reduces the receiver’s balance. |

A payer or refund recipient may differ from every beneficiary. Entering a payment records an existing transfer. It sends no money. Enter group members, including those with a zero balance, before referring to them in events. For percentages use whole-number ratios, e.g. 12.5% and 87.5% become 1 and 7. For pre-agreed exact shares, use the desired minor units as the weights and ensure they add up to the receipt amount. A missing participant incurs zero liability. An empty list of events is valid.

Positive closing balances are receivables. Negative balances are payable. Common errors such as excess precision, duplicate JSON keys, over-refunds or unknown IDs cause exit code 2. Success returns 0. Report files are created atomically on a filesystem that supports hard links. Existing paths are preserved.

## How each cent moves

1. **Charge.** Divide the paid total in proportion to the weights, take each whole minor-unit floor, and distribute the remainder to the largest fractional parts. An exact tie across the allocation cutoff rotates through the sorted member IDs in that tie group on successive occurrences. Different tie groups maintain separate positions. Input event order determines the rotation. This addresses repeat penny bias when the same two travelers split odd amounts.
2. **Refund.** Set each person’s cap to the rounded amount they originally bore. For a cumulative refund of R units, allocate the R highest quotients from each person's sequence cap/1, cap/2, …, cap/cap. Equal quotients favor the lower stable ID. Only the increase since the preceding refund is posted. Cumulative credits are monotone, splitting one reimbursement into many chunks gives the same total, and a full reversal restores every share exactly. Initializing each person's counter at floor(R × cap / original charge) skips a guaranteed prefix. Fewer than one additional placement per beneficiary on average remains.
3. **Settle.** The default chooses a minimum-count plan for up to 16 members with nonzero balances. Every suggestion pays directly from an opening debtor to an opening creditor. The CLI prints the transfer count, its lower bound and the method used.
4. **Check.** The verifier shares the input parser and independently derives charge shares with rational quotas. For refunds it checks the last credited and first uncredited quotients across members, along with cap and total constraints. It recomputes each posting and replays every proposed transfer until all balances reach zero. Current reports also carry an explicit method and lower bound. A separate forward subset calculation checks nontrivial optimality claims. Verification accepts alternative payment paths satisfying the same financial and minimality guarantees. Older version 1 reports remain verifiable and carry no minimum-count claim. SHA-256 binds the report to the exact input bytes, including formatting. The check verifies arithmetic against the supplied ledger. Receipt authenticity and unrecorded purchases require separate evidence.

## Choosing the payment plan

Consider the [reviewer's ten-cent receipt](examples/ten-cents.json). Alex owes four cents, Bo and Cai owe three each, Dee advanced six cents and Eli advanced four. Matching largest outstanding amounts in order can split Bo’s payment in two. Paying Alex’s four cents to Eli and the other two debts to Dee clears everyone in three payments. Since each of the three debtors must pay at least once, the fourth payment is avoidable.

```sh
python settle.py settle examples/ten-cents.json --method greedy
python settle.py settle examples/ten-cents.json --method exact
python settle.py verify examples/ten-cents.json evidence/ten-cents.report.json
```

| Method | Guarantee and cost |
|---|---|
| `auto` (default) | First tries a sorted greedy matching. When the result meets the larger of the debtor and creditor counts, that bound proves it is optimal immediately. Otherwise, groups with up to 16 nonzero balances use exact subset search. Larger groups keep the greedy plan with its lower bound and explicitly unproved minimum. |
| `greedy` | Deterministically matches sorted opening amounts with stable ID tie-breaks. Uses O(n log n) time for sorting. The same easy lower bound can certify some plans. |
| `exact` | Requires at most 16 nonzero members. Uses the easy proof when possible and otherwise solves the partition problem below. Exceeding the limit produces exit code 2. Zero-balance members do not affect the limit. |

**Why the search proves a minimum.** View a payment as an edge joining two people. Every connected component of a clearing plan has net zero. Connecting k people requires at least k−1 payments. If n nonzero members can form at most g disjoint zero-sum groups, every plan therefore needs at least n−g payments. Greedy matching *within* each such group takes at most k−1 payments because each payment clears at least one participant, and the last clears two. This attains the bound.

Any partition can be written as a permutation with a zero-sum prefix boundary after each group. Conversely, consecutive zero-sum prefix boundaries give disjoint groups. The subset program chooses which member comes last in each subset and maximizes its number of zero-sum boundaries. It reconstructs the winning partition and settles each group. Work is O(n × 2^n), with O(2^n) storage beyond the ledger. At 16 members there are 65,536 subsets. The plan assumes unrestricted direct transfers, a common currency and no per-pair restrictions or fees.

## Why this workflow

Trip organizers already enter weighted shares, canceled bookings and repayments into expense apps. An inspectable offline report is our design inference. We have no measured adoption or time-savings data. Research checked public instructions and API examples on 2026-12-01, without running the commercial apps.

| Reference | Evidence inspected and design response | Scope difference |
|---|---|---|
| [Splitwise refunds](https://kb.splitwise.com/balances-and-expenses/how-do-i-add-a-refund-or-reimbursement) and [debt simplification](https://kb.splitwise.com/balances-and-expenses/what-is-simplify-debts) | The help center describes canceled group flights and redistribution to friends. We link each credit to its charge and include the complete payment chain in the audit. | Manually entered offline records, one settlement currency and no payment integrations. |
| [tricount help](https://help.tricount.com/articles/how-can-i-manage-my-tricounts-and-expenses) | Their published rent example divides $1,050 as $400/$350/$300. Our [runnable fixture](examples/rent.json) assumes Alex fronts the rent and reproduces those individual shares with weights 8/7/6. Transfers have their own event type. | No bank feed or foreign exchange conversion. |
| [I Hate Money REST API](https://ihatemoney.readthedocs.io/en/latest/api.html) | The documented bill includes a payer, owing members and weights. Our format supports multiple payers and per-receipt weights. | Local input and saved files in place of hosted group accounts. |
| [Keep track of pennies](https://feedback.splitwise.com/forums/162446-general/suggestions/8259597-keep-track-of-pennies) | A user describes repeated odd-cent splits accumulating on the first person. The two-person expense examples rotate the tied extra cent between Bo and Cai. | Rotation applies to repeated identical tied groups, with immutable event order for replay. |

The cabin is an original illustrative fixture. The rent figures come from the linked tricount example. No private receipts or upstream code are included.

## Validation

[The V0 probe](evidence/refund_probe.py) compares cumulative refunds with a cent-by-cent reference across 5,887 checkpoints. [V1 checks](evidence/v1-tests.txt) cover the published rent example, exact cabin totals, rounding rotation, 120 seeded partial/full/refund-partition trials, tampered reports, bad input and atomic output preservation. [Independent acceptance](reviews/acceptance.md) covers V1 arithmetic and documents the five-person counterexample that led to the transfer optimizer. [V3 tests](evidence/v3-tests.txt) add an exhaustive transfer-amount oracle, tampered minimum claims, method choice and the size cutoff. Run `python evidence/compare.py` to reproduce the [255-profile comparison and 16-member timing](evidence/v3-comparison.txt). See [stage evidence](evidence/STAGES.md) for versions and review state.

## 独立终验与交付

本批验收所用代码为 `85f76272f`。各项复核均保留原始发现及修正后的结论。[独立评审](reviews/README.md) · [批次报告](../_lab/batches/20261201-993475da/report.md)
