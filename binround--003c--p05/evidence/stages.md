# Iteration record

## V0 · Convert fractional stock and whole commercial packs

Objective: verify the arithmetic where supplier minimums and fractional issue quantities interact. The executable prototype in replenishment.py uses integer millionths for stock quantities and whole numbers for purchase packs. With 3.5 m available, target 10 m and a 2.5 m pack, simple whole-pack rounding suggests three rolls; the supplier minimum raises the recommendation to four. The three unit tests exercise this case, a hold at the exact trigger and a six-place decimal round-trip. All three passed under Python 3.12. Document import, dated movement decisions and export still needed at this stage.

## V1 · End-to-end purchasing review

Objective: produce a buyer-readable sheet and an audit that reconciles it to open documents. Added CSV input with identity and unit checks, inclusive date filtering, statuses, exact quantities, segregated bin policies, source-file fingerprints, and atomic output. The supplied illustrative snapshot contains three bin policies and six document lines. Running the documented CLI produced examples/buy-sheet.csv and examples/audit.json. Reopening the reports confirmed the pump bin needs four rolls, the lathe bin needs two boxes, and the second pump bin stays at threshold. The JSON includes all three excluded documents. Seven tests with success, equality, precision, aliases and nine invalid-input subcases passed on Linux/Python 3.12.14. The output is a horizon snapshot. An earlier shortage can be concealed by a later receipt. Independent review and assessment of within-horizon supply risk remain open.

## V2 · Cross-check purchase sheets against their source audit

Independent purchasing review found that the CSV could not be unambiguously joined to the JSON calculation after input files changed. Both formats now carry the same versioned, content- and horizon-bound snapshot identifier. Tests check equality across formats and change on a one-date amendment. All original cutoff tests continue to pass.

## V3 · Detect a concealed interim shortage

Added one exact fixed-point rolling daily balance per bin/SKU. The CLI surfaces the first negative day and minimum balance alongside the cutoff recommendation. A ledger with opening 3, reservation 8 and later receipt 12 issues a final hold with an interim −5 shortage. Moving receipt and reservation to the same day removes that negative daily close. Actual end-of-day balances retain source document references.
