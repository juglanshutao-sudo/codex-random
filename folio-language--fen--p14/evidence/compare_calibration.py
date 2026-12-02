"""Compare two fixed gates, measuring leave-one-document-out and fixed holdouts."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import Detector, calibrate, documents, fit, ledger, measured, rejection, scored
from catalog_eval import collect, HISTORICAL, FRESH


def cv(rows, labels, policy):
    kept = correct = 0
    empty = []
    for doc in sorted({doc for doc, _, _ in rows}):
        rest = [row for row in rows if row[0] != doc]
        try:
            rule = calibrate(rest, labels, .95, policy)
        except ValueError as error:
            empty.append([doc, str(error)])
            continue
        for d, gold, score in rows:
            if d == doc and not rejection(score, rule):
                kept += 1
                correct += gold == score['best']
    return {'documents': len({d for d, _, _ in rows}), 'segments': len(rows),
            'accepted': kept, 'correct_accepted': correct, 'unfitted_folds': empty}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', type=Path, default=Path('/usr/share/locale'))
    args = cli.parse_args()
    ex = Path(__file__).resolve().parents[1] / 'examples'
    train, cal, challenge = (documents(ex / f) for f in ('train.jsonl', 'calibration.jsonl', 'test.jsonl'))
    seen = ledger(cal, ledger(train))
    all_authored = ledger(challenge, seen)
    used = set(seen['hashes'])
    historic, _ = collect(args.root, HISTORICAL, used)
    used.update(all_authored['hashes'])
    fresh, hashes = collect(args.root, FRESH, used)
    ledger(fresh, ledger(historic, all_authored))
    tables = fit(train)
    det = Detector(tables)
    c = scored(det, cal)
    cases = {'calibration': c, 'original_challenge': scored(det, challenge),
             'original_catalogs': scored(det, historic), 'fresh_catalogs': scored(det, fresh)}
    report = {'fresh_catalog_sha256': hashes}
    for policy in ('pooled', 'per-language'):
        rule = calibrate(c, tables, .95, policy)
        report[policy] = {'rule': rule, 'leave_one_cal_doc_out': cv(c, tables, policy),
                          **{key: measured(rows, rule, tables) for key, rows in cases.items()}}
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
