"""Independent end-to-end oracle. Uses the CLI, published bytes, and literal expectations only."""
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as XML

ROOT = Path(__file__).resolve().parents[1]
BASE = sorted((ROOT / "examples").glob("*.ofx"))


def call(db, *args, code=0):
    run = subprocess.run([sys.executable, ROOT / "relay.py", "--db", db, *args], capture_output=True)
    if run.returncode != code:
        raise ValueError(f"expected status {code}, got {run.returncode}: {run.stderr.decode()}")
    return run.stdout


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit_origins(db, report, files):
    source_rows, actual = {}, {}
    for file in files:
        raw = file.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        require(call(db, "source", digest) == raw, f"{file.name}: archive byte mismatch")
        root = XML.fromstring(raw)
        for stmt_idx, statement in enumerate(root.findall("./BANKMSGSRSV1/STMTTRNRS/STMTRS"), 1):
            scope = statement.find("BANKACCTFROM")
            account = tuple(scope.findtext(k, "") for k in ("BANKID", "BRANCHID", "ACCTID", "ACCTTYPE"))
            for idx, trn in enumerate(statement.findall("./BANKTRANLIST/STMTTRN"), 1):
                fields = {tag.tag: tag.text for tag in trn}
                fields["TRNAMT"] = Decimal(fields["TRNAMT"])
                source_rows[digest, stmt_idx, idx] = account, statement.findtext("CURDEF"), fields
    for event in report["events"]:
        account = tuple(event[k] for k in ("bankid", "branchid", "acctid", "accttype"))
        for alt in event["variants"]:
            fields = dict(alt["fields"])
            fields["TRNAMT"] = Decimal(fields["TRNAMT"])
            for origin in alt["origins"]:
                loc = origin["source"], origin["statement"], origin["position"]
                require(loc not in actual, f"repeated origin locator {loc}")
                actual[loc] = account, alt["currency"], fields
    require(actual == source_rows, "source observation and audit differ")
    return len(actual)


def check(db, expected_rows, expected_totals, expected_holds, files):
    expect_code = 3 if expected_holds else 0
    report = json.loads(call(db, "report", "--format", "json", "--require-clean", code=expect_code))
    rows = list(csv.DictReader(io.StringIO(call(db, "report", "--format", "csv").decode())))
    for exported in (report["active"], rows):
        observed = [(r["acctid"], r["fitid"], Decimal(r["amount"])) for r in exported]
        require(observed == expected_rows, f"active rows differ: {observed}")
    totals = [(t["currency"], Decimal(t["movement"])) for t in report["totals"]]
    require(totals == expected_totals, f"movement differs: {totals}")
    holds = Counter(i["code"] for h in report["holds"] for i in h["issues"])
    require(holds == Counter(expected_holds), f"hold reasons differ: {holds}")
    count = audit_origins(db, report, files)
    print(f"{len(files)} source(s), {count} original row locators, {len(rows)} active entries, {len(report['holds'])} held chains")
    for currency, value in totals:
        print(f"  {currency} {value:.2f} effective movement")
    return report


def main():
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "relay.sqlite"
        call(db, "import", *reversed(BASE[:3]))
        usd = ("0001", "C-9", Decimal("-3.75"))
        pay = ("0001", "P-9", Decimal("1000.10"))
        eur = ("0002", "C-7", Decimal("20.20"))
        totals = [("USD", Decimal("996.35")), ("EUR", Decimal("20.20"))]
        report = check(db, [usd, pay, eur], totals, [], BASE[:3])
        require(report["repeated_observations"] == 2, "expected two duplicate observations")
        call(db, "import", *BASE[:3])
        require(report == json.loads(call(db,"report","--format","json")), "replay changed report")
        call(db, "import", BASE[3])
        check(db, [usd, eur], [("USD", Decimal("-3.75")), totals[1]],
              ["fork", "missing-target", "conflicting-fitid"], BASE)
        ref = ROOT / "examples/reference/section-11-14-1.ofx"
        refdb = Path(tmp) / "reference.sqlite"
        call(refdb, "import", ref)
        example = check(refdb, [("999988","00002",Decimal(-200)), ("999988","00003",Decimal(-300))],
                        [("USD", Decimal(-500))], [], [ref])
        require(example["sources"][0]["statements"][0]["balance"] == "200.29", "ledger balance differs")
        print("Exact source retrieval, XML locator audit, JSON/CSV, strict status, hand totals and replay passed.")


if __name__ == "__main__":
    main()
