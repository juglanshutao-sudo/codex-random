#!/usr/bin/env python3
"""Export a chosen component witness as replayable pins after checking its sources."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

from allocation import Limits, solve
from batch_balance import ENCODING, cell, new_output, read_rows, record, review


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def checked_int(value, minimum, label):
    if type(value) is not int or value < minimum:
        raise ValueError(f"invalid review setting {label}")
    return value


def load_verified(path, bank_path, ledger_path):
    with path.open(encoding="utf-8") as handle:
        saved = json.load(handle)
    if not isinstance(saved, dict) or saved.get("schema_version") != 1:
        raise ValueError("expected a schema version 1 review")
    bounds = saved["bounds"]
    default = checked_int(bounds["default_decimal_places"], 0, "default scale")
    scales = bounds["currency_decimal_places"]
    if default > 9 or not isinstance(scales, dict) or any(
        not re.fullmatch("[A-Z]{3}", k) or type(v) is not int or not 0 <= v <= 9
        for k, v in scales.items()
    ):
        raise ValueError("invalid review currency scales")
    limits = Limits(*(checked_int(bounds[key], minimum, key) for key, minimum in [
        ("date_window_days", 0), ("max_group", 1), ("combinations_per_bank", 1),
        ("search_steps_per_component", 1)]))
    bank = read_rows(bank_path, scales, default)
    ledger = read_rows(ledger_path, scales, default)
    bank_records = [record(bank[k], scales, default) for k in sorted(bank)]
    ledger_records = [record(ledger[k], scales, default) for k in sorted(ledger)]
    fields = ("id", "date", "amount", "account", "currency")
    reviewed_bank = [{k: row[k] for k in fields} for row in saved["statements"]]
    if reviewed_bank != bank_records or saved["postings"] != ledger_records:
        raise ValueError("source mismatch: normalized bank or ledger rows differ from the saved review")
    old_locks = saved["locks"]
    if not isinstance(old_locks, dict) or any(
        not isinstance(group, list) or not all(isinstance(p, str) for p in group)
        for group in old_locks.values()
    ):
        raise ValueError("invalid existing locks in review")
    recalculated = review(bank, ledger, solve(bank, ledger, limits, old_locks), limits, scales, default, old_locks)
    if canonical(recalculated) != canonical(saved):
        raise ValueError("review mismatch: current sources, stored locks and bounds do not reproduce the saved report")
    return saved, bank, ledger, limits, {"bank": digest(bank_records), "ledger": digest(ledger_records)}


def select(saved, component_no, label):
    if not 1 <= component_no <= len(saved["components"]):
        raise ValueError("component number outside this review")
    component = saved["components"][component_no - 1]
    status = {r["id"]: r["status"] for r in saved["statements"]}
    if any(status[k] == "incomplete" for k in component["banks"]):
        raise ValueError("selected component has incomplete proofs: run a new review with larger budgets")
    if label == "primary":
        return component["primary"]
    match = re.fullmatch(r"alternative-([1-9][0-9]*)", label)
    if match and int(match[1]) <= len(component["alternatives"]):
        return component["alternatives"][int(match[1]) - 1]["allocation"]
    raise ValueError("unknown witness label; use the label in the selected component of witnesses.csv")


def export(saved, bank, ledger, limits, source_hashes, component, witness, out):
    allocation = select(saved, component, witness)
    locks = dict(saved["locks"])
    locks.update({key: group for key, group in allocation.items() if group})
    replay = solve(bank, ledger, limits, locks)
    for key, selected in allocation.items():
        if tuple(selected) != replay["chosen"][key] or (not selected and replay["states"][key] != "unmatched"):
            raise ValueError(f"replay failed to reproduce the reviewed decision for {key!r}")
    bounds = saved["bounds"]
    replay_args = ["--window", str(limits.window), "--max-group", str(limits.group),
                   "--combination-budget", str(limits.checks), "--search-budget", str(limits.search),
                   "--default-scale", str(bounds["default_decimal_places"])]
    for currency, scale in sorted(bounds["currency_decimal_places"].items()):
        replay_args.extend(["--scale", f"{currency}={scale}"])
    receipt = dict(schema_version=1, review_sha256=digest(saved), normalized_source_sha256=source_hashes,
                   component=component, witness=witness, allocation=allocation,
                   retained_locks=saved["locks"], lock_bank_count=len(locks),
                   replay_flags=replay_args, replay_matched_bounds=[replay["matched_lower"], replay["matched_upper"]],
                   selected_replay_status={k: replay["states"][k] for k in sorted(allocation)})
    with new_output(out) as stage:
        with (stage / "locks.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["bank_id", "posting_id", "id_encoding"])
            for key in sorted(locks):
                for post in sorted(locks[key]):
                    writer.writerow([cell(key), cell(post), ENCODING])
        (stage / "receipt.json").write_text(json.dumps(receipt, sort_keys=True, indent=2, ensure_ascii=False) + "\n",
                                            encoding="utf-8")
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path, help="saved review.json")
    parser.add_argument("bank", type=Path, help="bank source CSV")
    parser.add_argument("ledger", type=Path, help="posting source CSV")
    parser.add_argument("--component", required=True, type=int, help="one-based component from witnesses.csv")
    parser.add_argument("--witness", required=True, help="primary or alternative-N from that component")
    parser.add_argument("--out", required=True, type=Path, help="new directory for locks.csv and receipt.json")
    args = parser.parse_args(argv)
    try:
        inputs = load_verified(args.review, args.bank, args.ledger)
        receipt = export(*inputs, args.component, args.witness, args.out)
    except (ValueError, OSError, csv.Error, KeyError, TypeError, AttributeError) as error:
        print(f"export-locks: {error}", file=sys.stderr)
        return 2
    print(f"VERIFIED | component {args.component} {args.witness} | {receipt['lock_bank_count']} bank rows pinned | {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
