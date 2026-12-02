# Independent implementation and end-to-end review

Reviewer /root/p04, 2026-12-01 UTC. Frozen project commit `bbb1325e8493e393270a10ff89ef70afe48b51d0`. I did not implement or modify Statement Relay. Reviewed README, ledger.py, ofx_reader.py, relay.py, examples, existing tests and audit script. Used the frozen Git tree in a separate scratch directory with Python 3.12.14 and SQLite.

**Verdict.** The accounting outcome, source provenance, account separation and replay pass on the tested cases. Two reproducible diagnostic/input issues require correction. No real personal banking data was used.

## Verified workflows

```sh
git archive bbb1325e8493e393270a10ff89ef70afe48b51d0 statement-relay--b19e--p15 | tar -x -C /tmp/p15-review
cd /tmp/p15-review/statement-relay--b19e--p15
python3 -B -m unittest discover -s tests -v
python3 -B tools/audit_demo.py
```

All 11 tests passed, including mixed good/bad batch rollback, corrupted original detection, concurrent-currency correction hold, and missing database diagnostics. The audit completed its 3- and 4-source checks, including 14 distinct evidence locators; the reconstructed specification example returned −500.00 USD movement with a separate 200.29 balance.

I also built separate statements by hand with ElementTree. They contained the following transactions in source order. Branches A and B share the same bank, account number, account type, currency, and FITIDs. The leading zeros in identities are intentional.

| Source | Branch A | Branch B |
| --- | --- | --- |
| roots | 01 −7, u +11 | 01 +20 |
| replace | 02 replaces 01, −5.25 | 02 replaces 01, +18 |
| delete | 03 deletes 02 | — |

For every one of the six distinct arrival permutations I created a new SQLite DB, issued a separate CLI import for each source, then reopened the database on every subsequent CLI invocation. All six complete JSON reports matched. Only branch A/u +11 and branch B/02 +18 appeared in both CSV and JSON. Branch-local movement was +11 and +18 respectively. Reimporting all sources in reverse order plus a duplicate left the complete audit unchanged. Each of the three SHA-256 source queries yielded byte-identical original XML in each database. Each DB had three rows in documents and SQLite integrity_check returned ok. A separate 1,201-record correction chain resolved to only FITID 1200. These checks were implemented independently of the project's ledger and example generator.

## Findings for /root/p15

**R1 · statement period and balance dates bypass validation.** In each of three individually tested well-formed XML files, I changed one statement metadata field to an invalid value. DTASOF=20260230, DTSTART=not-a-date, and DTEND=20261301 all imported with exit zero. JSON emitted the invalid value verbatim as asof, start and end respectively. A caller can therefore see an accepted balance at a nonexistent date or a period with a non-date endpoint. This conflicts with the advertised date profile. Apply the existing date parser to each retained metadata field, and retain the import rollback/locator behavior. A minimal reproduction from the project root is below.

```sh
python3 - <<'PY'
from pathlib import Path
s=Path("examples/01-open.ofx").read_bytes()
Path("/tmp/invalid-period.ofx").write_bytes(s.replace(b"<DTSTART>20260201",b"<DTSTART>not-a-date"))
PY
python3 relay.py --db /tmp/invalid-period.sqlite import /tmp/invalid-period.ofx
python3 relay.py --db /tmp/invalid-period.sqlite report --format json
```

**R2 · cycle diagnostics name acyclic descendants as cycle members.** Construct four same-account REPLACE events using these (FITID, CORRECTFITID) pairs in order: (a,b), (b,a), (c,b), (d,c). The graph has the cycle a↔b, a fork at b, and a tail b→c→d. The entire component correctly enters a hold, and strict report returns 3. The actual JSON issues are `[{"code":"fork","ids":["b","a","c"]},{"code":"cycle","ids":["a","b","c","d"]}]`. Acyclic c and d survive Kahn elimination because their parents remain, so the residual set in ledger.classify cannot identify actual cycle members. Emit only proven cycle participants under the cycle diagnostic, while retaining the complete held component and fork. Expected cycle ids here are a and b.

```sh
python3 - <<'PY'
from pathlib import Path
from tools.make_examples import row,statement
pairs=[("a","b"),("b","a"),("c","b"),("d","c")]
rows=[row(k,str(i+3),k,target,"REPLACE") for i,(k,target) in enumerate(pairs)]
Path("/tmp/cycle-tail.ofx").write_bytes(statement([("0001","USD",rows,"0")]))
PY
python3 relay.py --db /tmp/cycle-tail.sqlite import /tmp/cycle-tail.ofx
python3 relay.py --db /tmp/cycle-tail.sqlite report --format json --require-clean
```

Review status at V1 is open for R1 and R2. No changes were made to the implementation by this reviewer.
