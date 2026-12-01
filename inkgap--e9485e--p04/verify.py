"""Verify the published ledger, interpolation, public commands, and full retraining."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from collections import defaultdict

import numpy as np

from model import ROOT, CONDITIONS, SEEDS, encode, load_data, parse_trace, review_ranks
from experiment import run


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_evidence():
    training, test = load_data()
    assert training.shape == (7494, 18) and test.shape == (3498, 18)
    assert len(set(map(tuple, training[:, :16])) & set(map(tuple, test[:, :16]))) == 0
    evidence = ROOT / "evidence"
    summary = read(evidence / "summary.json")
    with gzip.open(evidence / "rows.csv.gz", "rt", newline="") as f:
        groups = defaultdict(list)
        for row in csv.DictReader(f):
            groups[int(row["seed"]), row["condition"]].append(row)
    assert set(groups) == {(s, c) for s in SEEDS for c in CONDITIONS}
    for entry in summary["paired"]:
        rows = groups[entry["seed"], entry["condition"]]
        size = CONDITIONS.index(entry["condition"])
        assert len(rows) == len(test)
        pairs = defaultdict(int)
        for i, row in enumerate(rows):
            assert int(row["uci_test_row"]) == i + 1
            assert int(row["truth"]) == test[i, 16] and int(row["writer_local"]) == test[i, 17]
            ids = [int(x) for x in row["missing_indices"].split("|") if x]
            assert len(ids) == size and all(k in range(1, 7) for k in ids)
            if ids:
                assert ids == list(range(ids[0], ids[0] + size))
            pairs[row["clean_pred"] == row["truth"], row["aug_pred"] == row["truth"]] += 1
        assert [pairs[k] for k in [(True, True), (True, False), (False, True), (False, False)]] == [
            entry[k] for k in ("both_correct", "clean_only", "aug_only", "both_wrong")]
        for model in ("clean", "aug"):
            rank = [int(r[model + "_review_rank"]) for r in rows]
            assert sorted(range(len(rows)), key=lambda i: rank[i]) == sorted(
                range(len(rows)), key=lambda i: (float(rows[i][model + "_margin"]), i))
            assert sorted(rank) == list(range(1, len(rows) + 1))
        for policy in entry["review"]:
            model = policy["model"]
            slots = len(rows) * policy["budget_pct"] // 100
            released = [r for r in rows if int(r[model + "_review_rank"]) > slots]
            errors = sum(r["truth"] != r[model + "_pred"] for r in released)
            assert (slots, len(released), errors) == (policy["reviewed"], policy["released"], policy["release_errors"])
            assert np.isclose(errors / len(released), policy["release_error_rate"])
    return sum(map(len, groups.values()))


def check_inputs():
    # Nonlinear values at the masked points must never leak into features.
    x = [[i * 10, 70 - i * 10] for i in range(8)]
    gap = [*x[:2], None, None, *x[4:]]
    features = encode(np.array([parse_trace(gap)]))[0]
    assert np.allclose(features[:16], np.array(x).ravel())
    assert features[16:].tolist() == [0, 0, 1, 1, 0, 0, 0, 0]
    for invalid in ([None] * 8, [None, *x[1:]], [*x[:1], None, x[2], None, *x[4:]],
                    [[True, 1], *x[1:]], [[float("nan"), 1], *x[1:]], x[:-1]):
        try:
            parse_trace(invalid)
        except ValueError:
            continue
        raise AssertionError("invalid trace accepted")
    assert review_ranks([0.2, 0.05, 0.2]).tolist() == [2, 1, 3]


def cli(*args, check=True):
    return subprocess.run([sys.executable, str(ROOT / "inkgap.py"), *map(str, args)],
                          capture_output=True, text=True, check=check)


def check_workflow(tmp):
    result = json.loads(cli("predict", ROOT / "examples" / "trace.json").stdout)
    assert result["missing_indices"] == [5] and result["candidates"][0]["digit"] == 1
    queue = tmp / "ledger.json"
    queue.write_text(cli("triage", ROOT / "examples" / "batch.json", "--budget", "67").stdout)
    assert read(queue) == read(ROOT / "evidence" / "demo-triage.json")
    final = json.loads(cli("resolve", queue, ROOT / "examples" / "decisions.json").stdout)
    assert final == read(ROOT / "evidence" / "demo-resolved.json")
    assert final["records"][0]["final_digit"] == 7 and final["records"][0]["decision_source"] == "human"
    assert final["records"][-1]["final_digit"] == 2 and final["records"][-1]["decision_source"] == "model"
    bad = tmp / "invalid.json"
    bad.write_text("{}")
    assert cli("resolve", queue, bad, check=False).returncode == 2
    bad.write_text('[{"id":"x","trace":[]}]')
    assert cli("triage", bad, check=False).returncode == 2


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--retrain", action="store_true", help="recompute every predeclared trial and compare raw files")
    args = p.parse_args()
    count = check_evidence()
    check_inputs()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)
        check_workflow(path)
        if args.retrain:
            run(path)
            for name in ("summary.json", "rows.csv.gz", "counterexamples.json"):
                assert (path / name).read_bytes() == (ROOT / "evidence" / name).read_bytes(), name
    print(f"PASS {count:,} paired rows, nine conditions, 54 review policies, trace validation and CLI adjudication")
    if args.retrain:
        print("PASS full three-seed training reproduced summaries, counterexamples and raw ledger byte-for-byte")
