"""Plan storeroom replenishment from separate policy and movement CSV snapshots."""
import argparse
import csv
from datetime import date
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from replenishment import InvalidInput, Policy, SCALE, decide, quantity, units

POLICY_COLUMNS = "bin sku supplier issue_unit pack_unit pack_size min_packs on_hand minimum target".split()
MOVE_COLUMNS = "ref bin sku kind status due quantity unit".split()


def snapshot(path, columns):
    data = path.read_bytes()
    try:
        content = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InvalidInput(f"{path}: invalid UTF-8 at byte {exc.start}") from exc
    reader = csv.reader(io.StringIO(content, newline=""), strict=True)
    rows = []
    try:
        header = next(reader, [])
        if sorted(header) != sorted(columns):
            raise InvalidInput(f"{path}: expected unique columns {','.join(columns)}")
        for values in reader:
            if not values:
                continue
            if len(values) != len(header) or any(not value.strip() for value in values):
                raise InvalidInput(f"{path}:{reader.line_num}: empty or missing/extra CSV fields")
            rows.append((reader.line_num, dict(zip(header, (v.strip() for v in values)))))
    except csv.Error as exc:
        raise InvalidInput(f"{path}:{reader.line_num}: {exc}") from exc
    return rows, hashlib.sha256(data).hexdigest()


def read_date(value):
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return date.fromisoformat(value)
    except ValueError:
        pass
    raise InvalidInput(f"invalid date {value!r}, expected YYYY-MM-DD")


def parse_policy(row):
    args = row.copy()
    for field in ("on_hand", "minimum", "target", "pack_size"):
        try:
            args[field] = quantity(row[field])
        except InvalidInput as exc:
            raise InvalidInput(f"{field}: {exc}") from exc
    if args["pack_size"] <= 0:
        raise InvalidInput("pack_size must be positive")
    if args["minimum"] > args["target"]:
        raise InvalidInput("minimum exceeds target")
    if args["issue_unit"] == args["pack_unit"] and args["pack_size"] != SCALE:
        raise InvalidInput("identical issue and pack units require pack_size of 1")
    if not re.fullmatch(r"[0-9]{1,18}", row["min_packs"]):
        raise InvalidInput("min_packs must be a nonnegative integer of at most 18 digits")
    args["min_packs"] = int(row["min_packs"])
    return Policy(**args)


def parse_movement(policy, row, horizon):
    if row["kind"] not in ("receipt", "reservation"):
        raise InvalidInput("kind must be receipt or reservation")
    if row["status"] not in ("firm", "pending", "cancelled"):
        raise InvalidInput("status must be firm, pending or cancelled")
    due = read_date(row["due"])
    amount = quantity(row["quantity"])
    if amount == 0:
        raise InvalidInput("quantity must be positive")
    if row["unit"] == policy.issue_unit:
        normalized = amount
    elif row["unit"] == policy.pack_unit:
        if amount % SCALE:
            raise InvalidInput(f"quantity in {policy.pack_unit!r} must use whole packs")
        normalized = amount // SCALE * policy.pack_size
    else:
        raise InvalidInput(f"unknown unit {row['unit']!r} for {policy.sku}")
    if row["status"] != "firm":
        disposition = row["status"]
    elif due > horizon:
        disposition = "after_horizon"
    else:
        disposition = "included"
    return normalized, disposition


def plan(bins_path, moves_path, horizon):
    policy_rows, bins_hash = snapshot(bins_path, POLICY_COLUMNS)
    policies = {}
    for number, row in policy_rows:
        key = row["bin"], row["sku"]
        try:
            if key in policies:
                raise InvalidInput(f"duplicate bin and SKU {key}")
            policies[key] = parse_policy(row)
        except InvalidInput as exc:
            raise InvalidInput(f"{bins_path}:{number}: {exc}") from exc
    if not policies:
        raise InvalidInput(f"{bins_path}: at least one bin policy is required")
    movement_rows, moves_hash = snapshot(moves_path, MOVE_COLUMNS)
    totals = {key: {"receipt": 0, "reservation": 0} for key in policies}
    audited = {}
    for number, row in movement_rows:
        key = row["bin"], row["sku"]
        try:
            if row["ref"] in audited:
                raise InvalidInput(f"duplicate movement ref {row['ref']!r}")
            if key not in policies:
                raise InvalidInput(f"unknown bin and SKU {key}")
            policy = policies[key]
            normalized, disposition = parse_movement(policy, row, horizon)
            audited[row["ref"]] = dict(row, issue_unit=policy.issue_unit,
                                       normalized_quantity=units(normalized), disposition=disposition)
            if disposition == "included":
                totals[key][row["kind"]] += normalized
        except InvalidInput as exc:
            raise InvalidInput(f"{moves_path}:{number}: {exc}") from exc
    lines = [decide(policy, totals[key]["receipt"], totals[key]["reservation"])
             for key, policy in policies.items()]
    lines.sort(key=lambda row: (row["supplier"], row["bin"], row["sku"]))
    return {"through": horizon.isoformat(), "inputs_sha256": {"bins": bins_hash, "movements": moves_hash},
            "lines": lines, "movements": [audited[ref] for ref in sorted(audited)]}


def encode_report(report, kind):
    if kind == "json":
        return json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=["through", *report["lines"][0]], lineterminator="\n")
    writer.writeheader()
    for row in report["lines"]:
        writer.writerow(dict(row, through=report["through"]))
    return stream.getvalue()


def publish(output, content, inputs):
    if output is None:
        sys.stdout.write(content)
        return
    if output.exists() and any(output.samefile(source) for source in inputs):
        raise InvalidInput("output aliases an input file")
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, mode="w", encoding="utf-8",
                                         newline="", delete=False) as temp:
            temp_name = temp.name
            temp.write(content)
        os.replace(temp_name, output)
    finally:
        if temp_name is not None:
            Path(temp_name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bins", type=Path, help="Bin/SKU policies and usable on-hand counts (CSV)")
    parser.add_argument("movements", type=Path, help="Outstanding receipt and reservation lines (CSV)")
    parser.add_argument("--through", required=True, help="Inclusive movement due-date cutoff, YYYY-MM-DD")
    parser.add_argument("--format", choices=["csv", "json"], default="csv", help="Buy sheet or full movement audit")
    parser.add_argument("-o", "--output", type=Path, help="Output file (default: stdout)")
    args = parser.parse_args()
    try:
        report = plan(args.bins, args.movements, read_date(args.through))
        publish(args.output, encode_report(report, args.format), (args.bins, args.movements))
    except (OSError, InvalidInput) as exc:
        parser.exit(2, f"binround: {exc}\n")


if __name__ == "__main__":
    main()
