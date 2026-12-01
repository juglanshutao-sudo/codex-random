"""Build an account-scoped explanation for one FITID from the resolved evidence."""
from decimal import Decimal, localcontext

from ofx_reader import Account, fixed


def evidence_entry(fitid, variants, names):
    rows, values = [], []
    for variant in variants:
        origins = [origin | {"names": names[origin["source"]]} for origin in variant["origins"]]
        rows.append(variant | {"origins": origins})
        values.append(variant["fields"] | {"CURDEF": variant["currency"]})
    fields = {field for row in values for field in row}
    different = sorted(field for field in fields if len({row.get(field) for row in values}) > 1)
    return {"fitid": fitid, "different_fields": different, "variants": rows}


def revision_changes(entries):
    revisions = []
    before = Decimal(0)
    # Each operand is at most 32 characters, including its decimal point.
    with localcontext() as ctx:
        ctx.prec = 65
        for event in entries:
            variant, = event["variants"]
            fields = variant["fields"]
            operation = fields.get("CORRECTACTION", "POST")
            after = Decimal(0) if operation == "DELETE" else Decimal(fields["TRNAMT"])
            revisions.append({"fitid": event["fitid"], "operation": operation,
                              "target": fields.get("CORRECTFITID"), "currency": variant["currency"],
                              "change": fixed(after - before), "contribution": fixed(after)})
            before = after
    return revisions


def explain(report, fitid, filters):
    names = {s["sha256"]: s["names"] for s in report["sources"]}

    def account(entry):
        return Account(*(entry[field] for field in Account._fields))

    variants = {(account(e), e["fitid"]): e["variants"] for e in report["events"]}
    matches = []
    for chain in report["chains"] + report["holds"]:
        if fitid not in chain["ids"] or any(chain[k] != v for k, v in filters.items()):
            continue
        scope = account(chain)
        entries = [evidence_entry(key, variants.get((scope, key), []), names) for key in chain["ids"]]
        matches.append({"account": scope._asdict(), "state": chain["state"],
                        "issues": chain.get("issues", []), "evidence": entries,
                        "revisions": revision_changes(entries) if chain["state"] != "held" else []})
    if not matches:
        raise ValueError(f"no chain contains FITID {fitid!r} within the requested account scope")
    matches.sort(key=lambda item: account(item["account"]))
    return {"schema": 1, "requested_fitid": fitid, "matches": matches}


def print_trace(result):
    print(f"FITID {result['requested_fitid']} | {len(result['matches'])} matching account(s)")
    for match in result["matches"]:
        scope = match["account"]
        print(f"\n{scope['bankid']}/{scope['branchid']}/{scope['acctid']}/{scope['accttype']} | {match['state']}")
        for issue in match["issues"]:
            print(f"  HOLD {issue['code']}: {', '.join(issue['ids'])}")
        for step in match["revisions"]:
            target = f" on {step['target']}" if step["target"] is not None else ""
            print(f"  {step['fitid']} {step['operation']}{target}: {step['currency']} "
                  f"change {step['change']}, contribution {step['contribution']}")
        for event in match["evidence"]:
            print(f"  Evidence for {event['fitid']}: {len(event['variants'])} variant(s)")
            if event["different_fields"]:
                print("    Fields that differ: " + ", ".join(event["different_fields"]))
            for variant in event["variants"]:
                fields = variant["fields"]
                target = f" on {fields['CORRECTFITID']}" if "CORRECTFITID" in fields else ""
                print(f"    {fields['DTPOSTED']} {fields.get('CORRECTACTION', 'POST')}{target} "
                      f"{variant['currency']} {fields['TRNAMT']}")
                values = fields | {"CURDEF": variant["currency"]}
                for field in event["different_fields"]:
                    print(f"      {field} = {values.get(field, '(absent)')}")
                for origin in variant["origins"]:
                    print(f"      {', '.join(origin['names'])} [statement {origin['statement']}, "
                          f"row {origin['position']}] {origin['source']}")
