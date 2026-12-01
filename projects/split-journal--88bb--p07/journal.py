"""Read-only reconciliation of cash-register QIF exports."""
import argparse
import hashlib
import json
import re
import sys
from bisect import bisect_left
from collections import defaultdict
from datetime import date
from pathlib import Path

from decisions import confirm, load_decisions

REGISTERS = {"bank", "cash", "ccard", "oth a", "oth l"}
LISTS = {"cat", "class", "payee"}
MONEY = re.compile(r"([+-]?)([0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.([0-9]{1,2}))?")
TRANSFER = re.compile(r"\[([^\[\]]+)\](?:/([^/]+))?")


class QifError(ValueError):
    pass


def invalid(line, message):
    raise QifError(f"line {line}: {message}")


def cents(value, line):
    match = MONEY.fullmatch(value)
    if not match or len(value) > 80:
        invalid(line, f"invalid amount {value!r} (expected decimal units)")
    sign, whole, fraction = match.groups()
    magnitude = int(whole.replace(",", "")) * 100 + int((fraction or "").ljust(2, "0"))
    return -magnitude if sign == "-" else magnitude


def booking_date(value, order, line):
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return date.fromisoformat(value)
        match = re.fullmatch(r"([0-9]{1,2})\s*/\s*([0-9]{1,2})\s*([/'])\s*([0-9]{1,2}|[0-9]{4})", value)
        if match:
            first, second, sep, raw_year = match.groups()
            year = int(raw_year)
            if len(raw_year) == 1 and sep != "'":
                invalid(line, f"invalid date {value!r} for {order}")
            if len(raw_year) <= 2:
                year += 2000 if sep == "'" or year < 70 else 1900
            m, d = (first, second) if order == "mdy" else (second, first)
            return date(year, int(m), int(d))
    except ValueError:
        pass
    invalid(line, f"invalid date {value!r} for {order}")


def fields(rows, key):
    matches = [(line, value) for line, tag, value in rows if tag == key]
    if len(matches) > 1:
        invalid(matches[1][0], f"duplicate {key} field")
    return matches[0] if matches else (None, "")


def allocation(line, category, amount, memo, amount_lines, memo_line):
    target = None
    cls = category.partition("/")[2]
    if "[" in category or "]" in category:
        transfer = TRANSFER.fullmatch(category)
        if not transfer or not transfer[1].strip():
            invalid(line, f"invalid transfer category {category!r}")
        target, cls = transfer.groups()
        target = target.strip()
    return {"line": line or amount_lines[0], "category_line": line,
            "amount_lines": amount_lines, "memo_line": memo_line,
            "category": category, "class": cls or "",
            "target": target, "amount_cents": amount, "memo": memo}


def read_transaction(rows, account, order):
    line = rows[0][0]
    if not account:
        invalid(line, "missing account context (add !Account or use --account)")
    dline, raw_date = fields(rows, "D")
    when = booking_date(raw_date, order, dline or line)
    amounts = [(i, tag, cents(v, i)) for i, tag, v in rows if tag in {"T", "U"}]
    if not amounts:
        invalid(line, "missing transaction amount")
    if len({t for _, t, _ in amounts}) < len(amounts) or len({a for _, _, a in amounts}) != 1:
        invalid(amounts[-1][0], "duplicate or conflicting T/U amounts")
    amount = amounts[0][2]
    _, payee = fields(rows, "P")
    memo_line, memo = fields(rows, "M")
    _, number = fields(rows, "N")
    cat_line, category = fields(rows, "L")
    split_rows = []
    for n, tag, value in rows:
        if tag == "S":
            split_rows.append([(n, tag, value)])
        elif tag in {"E", "$"}:
            if not split_rows:
                invalid(n, f"orphan split field {tag}")
            split_rows[-1].append((n, tag, value))
        elif tag not in "DTUPMNLCA":
            invalid(n, f"unsupported transaction field {tag!r}")
    parts = []
    for part in split_rows:
        n, _, cat = part[0]
        an, amt = fields(part, "$")
        memo_at, ememo = fields(part, "E")
        parts.append(allocation(n, cat, cents(amt, an or n), ememo, [an], memo_at))
    amount_lines = [i for i, _, _ in amounts]
    if not parts:
        parts.append(allocation(cat_line, category, amount, memo, amount_lines, memo_line))
    diff = amount - sum(part["amount_cents"] for part in parts)
    return {"id": f"T{line}", "line": line, "account": account,
            "date": when.isoformat(), "date_line": dline, "amount_cents": amount,
            "amount_lines": amount_lines, "memo_line": memo_line, "payee": payee,
            "memo": memo, "reference": number, "split": bool(split_rows),
            "difference_cents": diff, "allocations": parts}


def parse(data, order, fallback):
    section, account, rows = None, fallback, []
    transactions = []
    for n, raw in enumerate(data.lstrip("\ufeff").splitlines(), 1):
        if not raw.strip():
            continue
        if raw.startswith("!"):
            if rows:
                invalid(n, "missing ^ terminator before header")
            header = raw.strip().lower()
            if header.startswith(("!option:", "!clear:")):
                continue
            if header == "!account":
                section = "account"
                account = None
            elif header.startswith("!type:") and header[6:] in REGISTERS | LISTS:
                section = header[6:]
            else:
                invalid(n, f"unsupported section {raw!r}")
        elif raw.strip() == "^":
            if not rows:
                invalid(n, "empty record")
            if section == "account":
                _, account = fields(rows, "N")
                if not account:
                    invalid(rows[0][0], "missing account name")
            elif section in REGISTERS:
                transactions.append(read_transaction(rows, account, order))
            rows = []
        else:
            if not section:
                invalid(n, "record before !Type or !Account")
            rows.append((n, raw[0], raw[1:].strip()))
    if rows:
        invalid(rows[0][0], "missing ^ terminator at end of file")
    if not transactions:
        raise QifError("no supported transactions in input")
    return transactions


def transfer_legs(transactions):
    legs = []
    for tx in transactions:
        for index, part in enumerate(tx["allocations"], 1):
            target = part["target"]
            if target is None:
                continue
            opening = (not tx["split"] and tx["payee"].casefold() == "opening balance"
                       and tx["account"] == target)
            if opening:
                continue
            leg = {"id": f"{tx['id']}.{index}", "line": part["line"],
                   "date": tx["date"], "account": tx["account"], "target": target,
                   "amount_cents": part["amount_cents"], "transaction": tx["id"],
                   "candidate_count": 0, "candidates": []}
            if tx["difference_cents"]:
                leg.update(status="withheld", reason="parent split is out of balance")
            elif target == tx["account"] or part["amount_cents"] == 0:
                leg.update(status="withheld", reason="self-transfer or zero amount")
            legs.append(leg)
    return legs


def reconcile(transactions, days, choices=()):
    legs = transfer_legs(transactions)
    days_by_id = {leg["id"]: date.fromisoformat(leg["date"]).toordinal() for leg in legs}
    pairs = confirm(choices, legs, days_by_id, days)
    groups = defaultdict(list)
    for leg in legs:
        if "status" not in leg:
            groups[leg["account"], leg["target"], leg["amount_cents"]].append(
                (days_by_id[leg["id"]], leg["id"]))
    for entries in groups.values():
        entries.sort()
    for leg in legs:
        if "status" in leg:
            continue
        entries = groups.get((leg["target"], leg["account"], -leg["amount_cents"]), [])
        day = days_by_id[leg["id"]]
        low = bisect_left(entries, (day - days,))
        high = bisect_left(entries, (day + days + 1,))
        leg["candidate_count"] = high - low
        leg["candidates"] = [key for _, key in entries[low:min(high, low + 20)]]
        leg["status"] = "ambiguous" if high > low else "unmatched"
    by_id = {leg["id"]: leg for leg in legs}
    for leg in legs:
        if leg["candidate_count"] == 1 and leg["status"] != "matched":
            other = by_id[leg["candidates"][0]]
            if other["candidate_count"] == 1:
                leg["status"] = other["status"] = "matched"
                pairs.append({"legs": [leg["id"], other["id"]], "method": "reciprocal",
                              "gap_days": abs(days_by_id[leg["id"]] - days_by_id[other["id"]])})
    return {"transactions": transactions, "transfers": legs, "pairs": pairs,
            "summary": {"transactions": len(transactions),
                        "imbalances": sum(bool(tx["difference_cents"]) for tx in transactions),
                        "matched_pairs": len(pairs),
                        **{f"{state}_legs": sum(leg["status"] == state for leg in legs)
                           for state in ("unmatched","ambiguous","withheld")}}}


def money(value):
    return f"{'-' if value < 0 else ''}{abs(value) // 100}.{abs(value) % 100:02d}"


def report_text(result):
    s = result["summary"]
    yield "Split Journal | reconciliation"
    yield (f"{s['transactions']} transactions | {s['imbalances']} splits out of balance | "
           f"{s['matched_pairs']} matched transfer pairs")
    for tx in result["transactions"]:
        yield f"\n{tx['id']}  {tx['date']}  {tx['account']}  {money(tx['amount_cents'])}  {tx['payee']}"
        for part in tx["allocations"]:
            cat = part["category"] or "(uncategorized)"
            sources = [f"amount lines {','.join(map(str, part['amount_lines']))}"]
            if part["category_line"] is not None:
                sources.append(f"category line {part['category_line']}")
            if part["memo_line"] is not None:
                sources.append(f"memo line {part['memo_line']}")
            yield f"  {cat}  {money(part['amount_cents'])}  {part['memo']}  [{', '.join(sources)}]"
        if tx["difference_cents"]:
            yield f"  IMBALANCE  parent less allocations = {money(tx['difference_cents'])}"
    yield "\nTRANSFER REVIEW"
    for leg in result["transfers"]:
        yield (f"{leg['id']}  {leg['status']}  {leg['account']} -> {leg['target']}  "
               f"{money(leg['amount_cents'])}  {leg.get('reason', '')}".rstrip())
        if leg["candidate_count"]:
            yield f"  candidates ({leg['candidate_count']}): {', '.join(leg['candidates'])}"
    for pair in result["pairs"]:
        yield f"pair {' / '.join(pair['legs'])}  {pair['method']}  ({pair['gap_days']} days apart)"
        if pair.get("reason"):
            yield f"  decision: {pair['reason']}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qif", help="QIF file path or - to read standard input")
    parser.add_argument("--account", help="source account for an unlabelled single-register file")
    parser.add_argument("--days", default=3, type=int, help="inclusive date tolerance (0..366, default 3)")
    parser.add_argument("--date-order", choices=("mdy", "dmy"), default="mdy",
                        help="numeric date order (default mdy); ISO dates accepted throughout")
    parser.add_argument("--encoding", default="utf-8-sig", help="input encoding (default utf-8-sig)")
    parser.add_argument("--format", choices=("text", "json", "decisions"), default="text",
                        help="decisions emits a blank, input-bound manual review template")
    parser.add_argument("--decisions", type=Path, help="replay an input-bound pair decision JSON file")
    parser.add_argument("--check", action="store_true", help="exit 1 if any review items remain")
    args = parser.parse_args(argv)
    if not 0 <= args.days <= 366:
        parser.error("--days must be in 0..366")
    try:
        raw = sys.stdin.buffer.read() if args.qif == "-" else Path(args.qif).read_bytes()
        txs = parse(raw.decode(args.encoding), args.date_order, args.account)
        digest = hashlib.sha256(raw).hexdigest()
        policy = {"days": args.days, "date_order": args.date_order,
                  "account": args.account, "encoding": args.encoding}
        if args.format == "decisions":
            if args.decisions or args.check:
                raise ValueError("use --format decisions on its own to create a blank template")
            print(json.dumps({"input_sha256": digest, "policy": policy, "pairs": []}, indent=2))
            return 0
        choices = load_decisions(args.decisions, digest, policy) if args.decisions else []
        result = reconcile(txs, args.days, choices)
        result.update(input_sha256=digest, policy=policy)
        if args.format == "json":
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print("\n".join(report_text(result)))
        summary = result["summary"]
        return int(args.check and any(summary[k] for k in (
            "imbalances", "unmatched_legs", "ambiguous_legs", "withheld_legs")))
    except (ValueError, LookupError, OSError) as exc:
        parser.exit(2, f"journal: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
