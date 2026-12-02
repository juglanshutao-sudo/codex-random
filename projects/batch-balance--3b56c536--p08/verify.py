"""Reproduce sample exports, challenge the CLI, compare independent exact optima."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import date

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tests"))
from oracle import raw_trials
from decision import test_decisions, test_id_encoding
from allocation import Limits, Row, solve
from batch_balance import parse_money

if not __debug__:
    raise RuntimeError("validation requires enabled assertions")


def run(*args, code=0):
    call = subprocess.run([sys.executable, "-B", str(ROOT / "batch_balance.py"), *map(str, args)],
                          cwd=ROOT, capture_output=True, text=True)
    assert call.returncode == code, (args, call.returncode, call.stdout, call.stderr)
    return call


def fixture(directory, name, rows):
    path = directory / name
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "date", "amount", "account", "currency"])
        writer.writerows(rows)
    return path


def test_workflow(tmp):
    def compare(out, name):
        for filename in ["review.json", "decisions.csv", "witnesses.csv"]:
            assert (out / filename).read_bytes() == (ROOT / "evidence" / name / filename).read_bytes(), filename

    sample = [ROOT / "sample" / (n + ".csv") for n in ["bank", "ledger"]]
    base = tmp / "base"
    run(*sample, "--out", base)
    compare(base, "sample-review")
    report = json.loads((base / "review.json").read_text())
    statements = {row["id"]: row for row in report["statements"]}
    assert report["complete"] and report["matched_lower"] == report["matched_upper"] == 7
    assert statements["DEP-11"]["chosen_postings"] == ["CARD-Z"]
    assert statements["DEP-12"]["chosen_postings"] == ["CARD-X"]
    assert all(statements[key]["status"] == "ambiguous" for key in ["DEP-21", "DEP-22"])
    assert statements["DEP-31"]["chosen_postings"] == ["FEE-31", "GROSS-31"]
    assert statements["DEP-31"]["day_offsets"] == [-1, -2]
    assert statements["DEP-41"]["status"] == "unmatched"
    assert set(report["residuals_in_primary"]["unused_postings"]) == {"CARD-Y","OTHER-FX","OTHER-BOOK","LATE-DETAIL"}
    for idx, path in enumerate(sample):
        lines = path.read_text().splitlines()
        (tmp / f"reverse{idx}.csv").write_text("\n".join(lines[:1] + lines[1:][::-1]) + "\n")
    reverse = tmp / "reverse"
    run(tmp / "reverse0.csv", tmp / "reverse1.csv", "--out", reverse)
    compare(reverse, "sample-review")
    pin = tmp / "pin"
    run(*sample, "--locks", ROOT / "sample/lock.csv", "--out", pin)
    compare(pin, "pinned-review")
    pinned = json.loads((pin / "review.json").read_text())
    assert {r["id"]: r["status"] for r in pinned["statements"]}["DEP-21"] == "locked"
    assert {r["id"]: r["chosen_postings"] for r in pinned["statements"]}["DEP-22"] == ["KIOSK-EAST"]
    cap = tmp / "cap"
    run(*sample, "--combination-budget", 1, "--out", cap, code=3)
    compare(cap, "capped-review")
    capped = json.loads((cap / "review.json").read_text())
    assert not capped["complete"] and capped["matched_lower"] <= 7 <= capped["matched_upper"]
    conflict = tmp / "conflict.csv"
    conflict.write_text("bank_id,posting_id\nDEP-21,KIOSK-WEST\nDEP-22,KIOSK-WEST\n")
    bad = tmp / "bad"
    assert "conflicting locks" in run(*sample, "--locks", conflict, "--out", bad, code=2).stderr
    assert not bad.exists()
    assert "already exists" in run(*sample, "--out", base, code=2).stderr
    run(*sample, "--search-budget", "1", "--out", tmp / "searchcap", code=3)


def test_card_examples():
    def table(**items):
        return {k: Row(k, date(2026, 1, 1), v, "A", "EUR") for k, v in items.items()}
    b = table(A=100, B=60)
    l = table(x=60,y=40,z=100)
    first = solve(b, l, Limits(group=2))
    assert first["states"] == {"A":"forced","B":"forced"}
    extra = solve(b, {**l, **table(w=60)}, Limits(group=2))
    assert extra["states"] == {"A":"ambiguous","B":"ambiguous"}
    assert len(extra["components"][0]["alternatives"]) == 2
    # Both optima can leave a different bank unmatched; zero means "allocated"
    # only when a nonempty group of zero signed value is present.
    tied = solve(table(A=0,B=0), table(z=0), Limits())
    assert tied["matched_lower"] == 1 and set(tied["states"].values()) == {"ambiguous"}
    # x and y each have only one candidate; the unavailable second combination
    # for x could change y. Even the complete neighbor must disclose truncation.
    neighbor_banks = {**table(A=1), "B": Row("B", date(2026, 1, 2), 2, "A", "EUR")}
    neighbor_posts = {"x": Row("x", date(2025, 12, 31), 1, "A", "EUR"),
                      "y": Row("y", date(2026, 1, 2), 2, "A", "EUR")}
    capped = solve(neighbor_banks, neighbor_posts, Limits(window=1, group=1, checks=1))
    assert capped["enumeration"]["B"]["complete"]
    assert capped["states"] == {"A":"incomplete","B":"incomplete"}
    partial = solve(table(A=60), table(x=60, y=60), Limits(group=1, search=1))
    assert partial["matched_lower"] == partial["matched_upper"] == 1
    assert partial["states"] == {"A":"incomplete"}
    sacrificed = solve(table(A=100,B=60,C=40), table(x=60,y=40), Limits(group=2))
    assert sacrificed["states"] == {"A":"unmatched","B":"forced","C":"forced"}
    net = solve(table(A=100), table(s=101, f=-1), Limits(group=1))
    assert net["states"]["A"] == "unmatched"


def test_input(tmp):
    b = fixture(tmp, "yen.csv", [["=BANK","2026-01-01","12","@venue","JPY"]])
    l = fixture(tmp, "yen-items.csv", [["@sale","2026-01-01","12","@venue","JPY"]])
    run(b, l, "--scale", "JPY=0", "--out", tmp / "yen")
    out = json.loads((tmp / "yen/review.json").read_text())
    assert out["statements"][0]["amount"] == "12" and out["statements"][0]["id"] == "=BANK"
    assert "'=BANK" in (tmp / "yen/decisions.csv").read_text()
    assert "'@sale" in (tmp / "yen/witnesses.csv").read_text()
    for i, (field, value) in enumerate([("amount","12.0"), ("amount","1e2"), ("amount","1,000"),
                                        ("date","2026-02-30"), ("date","20260101"), ("currency","eur"), ("id"," ")]):
        idx = {"id":0, "date":1, "amount":2, "currency":4}[field]
        raw = ["a","2026-01-01","12","S","JPY"]
        raw[idx] = value
        wrong = fixture(tmp, f"bad{i}.csv", [raw])
        run(wrong, l, "--scale", "JPY=0", "--out", tmp / "never", code=2)
    assert parse_money("-100.050", 3) == -100050
    assert parse_money("9007199254740993.01", 2) == 900719925474099301
    duplicate = fixture(tmp, "dup.csv", [["a","2026-01-01","1","S","EUR"]] * 2)
    assert "duplicate ID" in run(duplicate, l, "--out", tmp / "never", code=2).stderr
    empty = fixture(tmp, "empty.csv", [])
    run(empty, empty, "--out", tmp / "empty")
    assert not (tmp / "never").exists()


def main():
    with tempfile.TemporaryDirectory() as directory:
        test_workflow(Path(directory))
        test_input(Path(directory))
        test_decisions(Path(directory))
        test_id_encoding(Path(directory))
    test_card_examples()
    trials = raw_trials()
    assert trials == json.loads((ROOT / "evidence/oracle-trials.json").read_text())
    raw = subprocess.check_output([sys.executable, "-B", str(ROOT / "evidence/v0_probe.py")])
    assert raw == (ROOT / "evidence/v0.json").read_bytes()
    print("Verified deterministic exports, locks, both budgets, input diagnostics, card cases, V0 and 224 independent optimum/witness trials, CSV identity, source-checked decision export and lock replay.")


if __name__ == "__main__":
    main()
