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
3. **Settle.** Match debtors and creditors in descending opening amount, breaking ties by ID. The resulting proposals preserve each balance. The V1 matching rule has no minimum-payment-count guarantee.
4. **Check.** The verifier shares the input parser and independently derives charge shares with rational quotas. For refunds it checks the last credited and first uncredited quotients across members, along with cap and total constraints. It recomputes each posting and replays every proposed transfer until all balances reach zero. Any valid fully clearing transfer plan is equivalent for replay purposes. SHA-256 binds the report to the exact input bytes, including formatting. The check verifies arithmetic against the supplied ledger. Receipt authenticity and unrecorded purchases require separate evidence.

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

[The V0 probe](evidence/refund_probe.py) compares cumulative refunds with a cent-by-cent reference across 5,887 checkpoints. [V1 checks](evidence/v1-tests.txt) cover the published rent example, exact cabin totals, rounding rotation, 120 seeded partial/full/refund-partition trials, tampered reports, bad input and atomic output preservation. See [stage evidence](evidence/STAGES.md) for the version and independent review state.
