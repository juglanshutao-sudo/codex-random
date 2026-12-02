#!/usr/bin/env python3
"""Read two bank/ledger CSVs and export a reproducible allocation review."""
import argparse
from collections import defaultdict
from contextlib import contextmanager
import csv
from datetime import date
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

from allocation import Limits, Row, solve


def read_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        fields = reader.fieldnames or []
        if len(set(fields)) != len(fields) or not set(required).issubset(fields):
            raise ValueError(f"{path}: require unique headers including {', '.join(required)}")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path}:{reader.line_num}: wrong column count")
            for key in required:
                if not row[key].strip() or row[key] != row[key].strip():
                    raise ValueError(f"{path}:{reader.line_num}: blank or padded {key}")
            yield reader.line_num, row


def parse_money(value, scale):
    match = re.fullmatch(r"([+-]?)([0-9]+)(?:\.([0-9]+))?", value)
    if match is None or len(match[3] or "") > scale:
        raise ValueError(f"invalid amount {value!r} for scale {scale}")
    digits = match[2] + (match[3] or "").ljust(scale, "0")
    return int(digits) * (-1 if match[1] == "-" else 1)


def money(value, scale):
    sign = "-" if value < 0 else ""
    digits = str(abs(value)).zfill(scale + 1)
    return sign + (f"{digits[:-scale]}.{digits[-scale:]}" if scale else digits)


def read_rows(path, scales, default):
    table = {}
    for number, raw in read_csv(path, ["id", "date", "amount", "account", "currency"]):
        try:
            key, cur = raw["id"], raw["currency"]
            if key in table:
                raise ValueError(f"duplicate ID {key!r}")
            if not re.fullmatch(r"[A-Z]{3}", cur):
                raise ValueError("currency requires three uppercase ASCII letters")
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw["date"]):
                raise ValueError("date requires YYYY-MM-DD")
            day = date.fromisoformat(raw["date"])
            table[key] = Row(key, day, parse_money(raw["amount"], scales.get(cur, default)), raw["account"], cur)
        except ValueError as error:
            raise ValueError(f"{path}:{number}: {error}") from error
    return table


def record(row, scales, default):
    return dict(id=row.id, date=row.day.isoformat(), account=row.account, currency=row.currency,
                amount=money(row.amount, scales.get(row.currency, default)))


def totals(rows, scales, default):
    amounts = defaultdict(list)
    for row in rows:
        amounts[(row.account, row.currency)].append(row.amount)
    return [dict(account=account, currency=cur, rows=len(values),
                 signed_net=money(sum(values), scales.get(cur, default)))
            for (account, cur), values in sorted(amounts.items())]


def review(bank, ledger, result, limits, scales, default, locks):
    chosen = result["chosen"]
    used = {p for group in chosen.values() for p in group}
    unused = [ledger[k] for k in sorted(ledger.keys() - used)]
    unmatched = [bank[k] for k in sorted(bank) if not chosen[k]]
    statements = []
    for key in sorted(bank):
        line = bank[key]
        group = chosen[key]
        statements.append(dict(**record(line, scales, default), status=result["states"][key],
                               chosen_postings=group,
                               chosen_sum=money(sum(ledger[p].amount for p in group), scales.get(line.currency, default)),
                               day_offsets=[(ledger[p].day - line.day).days for p in group]))
    return dict(schema_version=1, objective="maximum number of allocated bank rows, respecting locks",
                bounds=dict(date_window_days=limits.window, max_group=limits.group,
                            combinations_per_bank=limits.checks, search_steps_per_component=limits.search,
                            default_decimal_places=default, currency_decimal_places=scales),
                complete=result["complete"], matched_lower=result["matched_lower"], matched_upper=result["matched_upper"],
                bank_count=len(bank), posting_count=len(ledger), locks=locks, statements=statements,
                postings=[record(ledger[k], scales, default) for k in sorted(ledger)],
                components=result["components"], enumeration=result["enumeration"],
                residuals_in_primary=dict(unmatched_bank=[r.id for r in unmatched],
                                          unused_postings=[r.id for r in unused],
                                          bank_totals=totals(unmatched, scales, default),
                                          ledger_totals=totals(unused, scales, default)))


# Prefix spreadsheet-active text cells in operator-facing CSVs. JSON keeps raw IDs.
def cell(value):
    if isinstance(value, str) and value[:1] in ("'", "=", "+", "-", "@", "\t", "\r", "\n"):
        return "'" + value
    return value


ENCODING = "apostrophe-v1"


def decode_lock_id(value):
    decoded = value[1:] if value.startswith("'") else value
    if cell(decoded) != value:
        raise ValueError(f"malformed {ENCODING} lock ID {value!r}")
    return decoded


def read_locks(path):
    locks = defaultdict(list)
    for number, raw in read_csv(path, ["bank_id", "posting_id"]):
        encoding = raw.get("id_encoding", "")
        if encoding and encoding != ENCODING:
            raise ValueError(f"{path}:{number}: unknown lock ID encoding {encoding!r}")
        bank_id, posting_id = raw["bank_id"], raw["posting_id"]
        if encoding:
            bank_id, posting_id = decode_lock_id(bank_id), decode_lock_id(posting_id)
        locks[bank_id].append(posting_id)
    return {k: sorted(group) for k, group in sorted(locks.items())}


@contextmanager
def new_output(path):
    if path.exists() or path.is_symlink():
        raise ValueError(f"output path already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".batch-balance-", dir=path.parent))
    try:
        yield stage
        stage.rename(path)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def write_outputs(path, report):
    statements = {row["id"]: row for row in report["statements"]}
    postings = {row["id"]: row for row in report["postings"]}
    with (path / "review.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, sort_keys=True, indent=2, ensure_ascii=False)
        f.write("\n")
    with (path / "decisions.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["bank_id", "date", "account", "currency", "amount", "status", "chosen_postings_json", "exact_sum"])
        for row in statements.values():
            writer.writerow([cell(row["id"]), row["date"], cell(row["account"]), row["currency"], row["amount"],
                             row["status"], json.dumps(row["chosen_postings"], ensure_ascii=False), row["chosen_sum"]])
    with (path / "witnesses.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["component", "witness", "differs_for_bank", "bank_id", "bank_date", "bank_amount",
                         "posting_id", "posting_date", "posting_amount", "days_from_bank", "account", "currency"])
        def emit(group_id, witness, changed, mapping):
            for bank_id in sorted(mapping):
                row = statements[bank_id]
                for posting_id in mapping[bank_id] or [None]:
                    post = postings.get(posting_id)
                    offset = ((date.fromisoformat(post["date"]) - date.fromisoformat(row["date"])).days
                              if post else "")
                    writer.writerow([group_id, witness, cell(changed), cell(bank_id), row["date"], row["amount"],
                                     cell(posting_id) if post else "", post["date"] if post else "",
                                     post["amount"] if post else "", offset, cell(row["account"]), row["currency"]])
        if report["locks"]:
            emit("pins", "locked", "", report["locks"])
        for index, component in enumerate(report["components"], 1):
            emit(index, "primary", "", component["primary"])
            for number, alt in enumerate(component["alternatives"], 1):
                emit(index, f"alternative-{number}", alt["for_bank"], alt["allocation"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("bank", type=Path, help="bank CSV with id,date,amount,account,currency")
    parser.add_argument("ledger", type=Path, help="signed posting CSV with the same columns")
    parser.add_argument("--out", type=Path, required=True, help="new review directory")
    parser.add_argument("--locks", type=Path, help="CSV with bank_id,posting_id, one row per pinned posting")
    parser.add_argument("--window", type=int, default=3, help="inclusive absolute date distance in days")
    parser.add_argument("--max-group", type=int, default=3, help="largest allowed posting group")
    parser.add_argument("--combination-budget", type=int, default=50000, help="subset checks per bank")
    parser.add_argument("--search-budget", type=int, default=100000, help="choice checks per component, including proofs")
    parser.add_argument("--default-scale", type=int, default=2, help="decimal places for unspecified currencies (0–9)")
    parser.add_argument("--scale", action="append", default=[], metavar="CCY=N", help="currency-specific decimal places (repeatable)")
    args = parser.parse_args(argv)
    try:
        limits = Limits(args.window, args.max_group, args.combination_budget, args.search_budget)
        if limits.window < 0 or min(limits.group, limits.checks, limits.search) < 1:
            raise ValueError("window must be nonnegative and group/budget limits positive")
        if not 0 <= args.default_scale <= 9:
            raise ValueError("default-scale must be 0–9")
        scales = {}
        for entry in args.scale:
            match = re.fullmatch(r"([A-Z]{3})=([0-9])", entry)
            if not match or match[1] in scales:
                raise ValueError(f"invalid or repeated currency scale {entry!r}, expected CCY=N")
            scales[match[1]] = int(match[2])
        bank = read_rows(args.bank, scales, args.default_scale)
        ledger = read_rows(args.ledger, scales, args.default_scale)
        locks = read_locks(args.locks) if args.locks else {}
        result = solve(bank, ledger, limits, locks)
        report = review(bank, ledger, result, limits, scales, args.default_scale, locks)
        with new_output(args.out) as stage:
            write_outputs(stage, report)
    except (ValueError, OSError, csv.Error) as error:
        print(f"batch-balance: {error}", file=sys.stderr)
        return 2
    complete = report["complete"]
    print(f"{'COMPLETE' if complete else 'INCOMPLETE'} | matched {report['matched_lower']}..{report['matched_upper']}"
          f" / {len(bank)} | {sum(r['status']=='ambiguous' for r in report['statements'])} ambiguous | {args.out}")
    return 0 if complete else 3


if __name__ == "__main__":
    raise SystemExit(main())
