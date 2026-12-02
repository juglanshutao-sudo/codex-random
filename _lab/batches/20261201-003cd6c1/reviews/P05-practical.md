# Binround · independent buyer workflow review

Reviewer `/root/review_practical`, 2026-12-02 UTC, V1. Reviewed both implementation files, README, inputs, saved results and tests. All commands below run from the project directory with CPython 3.12.14.

## Reopen the buyer's output

```sh
t=$(mktemp -d)
python3 -B -m unittest discover -s tests -v
python3 -B binround.py examples/bins.csv examples/movements.csv --through 2026-12-07 -o "$t/buy.csv"
python3 -B binround.py examples/bins.csv examples/movements.csv --through 2026-12-07 --format json -o "$t/audit.json"
cmp "$t/buy.csv" examples/buy-sheet.csv
cmp "$t/audit.json" examples/audit.json
sha256sum "$t/buy.csv" "$t/audit.json" binround.py replenishment.py
```

Seven tests passed. Both comparisons returned 0. After reopening via csv.DictReader and json.load, LATHE was −9 available and 2 packs, PUMP-1 3.5 and 4, PUMP-2 5 and 0. I also changed the first pack size to 1.0000001 in a scratch copy. The command exited 2 with the failing field and retained the preceding report byte for byte. A quoted supplier with an internal CR round-tripped on this Python version.

```text
580dbfd8e79d0eccc34d6a7cd11bd48009c8920bc4f4dc57118ec222c125d076  buy.csv
1e84338a4432a3f0c49e41509dc33ba3d31f50d352355ccc2eecc37a3391ef79  audit.json
b2fec13fa572bc32bebedcef7212866ffa89ed6c581cba726e6a4ff29ad0e8e2  binround.py
4c02da557a1ee0f6ca9932d97863954f46f46aa45e316a78cb5ee1271e3919d3  replenishment.py
```

## Buyer decision that changes with the date

```sh
cat > "$t/bins.csv" <<'DATA'
bin,sku,supplier,issue_unit,pack_unit,pack_size,min_packs,on_hand,minimum,target
STORE,X,Parts,ea,box,5,1,3,3,10
DATA
cat > "$t/moves.csv" <<'DATA'
ref,bin,sku,kind,status,due,quantity,unit
WO,STORE,X,reservation,firm,2026-12-02,8,ea
PO,STORE,X,receipt,firm,2026-12-05,12,ea
DATA
for day in 2026-12-02 2026-12-07; do
  python3 -B binround.py "$t/bins.csv" "$t/moves.csv" --through "$day"
done
```

At the first cutoff availability is −5, with 3 packs recommended. At the second it is 7, with a hold and 0 packs. A buyer generating the December 7 sheet gets no visible signal that the operation was short 5 units on December 2. Both arithmetic answers obey the stated cutoff model. A practical improvement would retain the later buying decision and show the first shortage date or worst projected day-end balance. Group same-day receipts and reservations, specify how the opening snapshot relates to overdue movements, and cover a same-day offset and a later replenishment.

IBM's troubleshooting case reproduces the disappearance of eligible orders when order/issue conversion is missing. I verified the Odoo 18 example with max 20, forecast 7 and multiple 3 yielding order 12. These sources support the documented business problem and distinct rounding contract. Actual purchasing adoption, cost and lead time remain unmeasured. [IBM case](https://www.ibm.com/support/pages/node/95905) · [Odoo versioned rule and worked example](https://raw.githubusercontent.com/odoo/documentation/18.0/content/applications/inventory_and_mrp/inventory/warehouses_storage/replenishment/reordering_rules.rst)
