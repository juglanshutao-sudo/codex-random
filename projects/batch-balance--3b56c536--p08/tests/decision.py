"""End-to-end lock decisions, source checks and reversible operator-facing IDs."""
import csv
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def cli(script, *args, code=0):
    cmd = [sys.executable, "-B", str(ROOT / script), *map(str, args)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == code, (cmd, result.stdout, result.stderr)
    return result


def data(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "date", "amount", "account", "currency"])
        for key, account in rows:
            writer.writerow([key, "2026-01-01", 25, account, "USD"])


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def compare(a, b):
    for path in b.iterdir():
        assert (a / path.name).read_bytes() == path.read_bytes(), path.name


def test_decisions(tmp):
    bank, ledger = ROOT / "sample/bank.csv", ROOT / "sample/ledger.csv"
    original = ROOT / "evidence/sample-review/review.json"
    decision = tmp / "chosen"
    cli("export_locks.py", original, bank, ledger, "--component", 2, "--witness", "alternative-1", "--out", decision)
    compare(decision, ROOT / "evidence/witness-decision")
    receipt = json.loads((decision / "receipt.json").read_text())
    replay = tmp / "replayed"
    cli("batch_balance.py", bank, ledger, "--locks", decision / "locks.csv", *receipt["replay_flags"], "--out", replay)
    compare(replay, ROOT / "evidence/witness-replay")
    assert receipt["allocation"] == {"DEP-21":["KIOSK-WEST"], "DEP-22":["KIOSK-EAST"]}
    # A subsequent decision preserves both earlier locks.
    followup = tmp / "later"
    cli("export_locks.py", replay / "review.json", bank, ledger, "--component", 1, "--witness", "primary", "--out", followup)
    f = json.loads((followup / "receipt.json").read_text())
    assert f["retained_locks"] == receipt["allocation"] and f["lock_bank_count"] == 4

    changed = tmp / "changed.csv"
    changed.write_text(ledger.read_text().replace("Separate sales summary", "Revised memo only"))
    cli("export_locks.py", original, bank, changed, "--component", 2, "--witness", "alternative-1", "--out", tmp / "memo")
    compare(tmp / "memo", decision)
    changed.write_text(ledger.read_text().replace("40.00", "40.01"))
    tampered = tmp / "edited.json"
    altered = json.loads(original.read_text())
    altered["components"][1]["alternatives"][0]["allocation"]["DEP-21"] = ["KIOSK-EAST"]
    tampered.write_text(json.dumps(altered))
    never = tmp / "no-decision"
    for reviewed, source, number, label, msg in [
        (original, changed, 2, "alternative-1", "source mismatch"),
        (tampered, ledger, 2, "alternative-1", "review mismatch"),
        (ROOT / "evidence/capped-review/review.json", ledger, 1, "primary", "incomplete proofs"),
        (original, ledger, 80, "primary", "component number"),
        (original, ledger, 2, "alternative-3", "unknown witness"),
    ]:
        reject = cli("export_locks.py", reviewed, bank, source, "--component", number,
                     "--witness", label, "--out", never, code=2)
        assert msg in reject.stderr and not never.exists(), reject.stderr
    assert "already exists" in cli("export_locks.py", original, bank, ledger, "--component", 2,
                                  "--witness", "primary", "--out", decision, code=2).stderr


def test_id_encoding(tmp):
    bank, ledger = tmp / "bank-ids.csv", tmp / "ledger-ids.csv"
    group = [(k, "@venue") for k in ["=BANK", "'=BANK"]]
    data(bank, [*group, ("OTHER", "'@venue")])
    data(ledger, [("-01", "@venue"), ("'-01", "@venue"), ("other", "'@venue")])
    out = tmp / "ids"
    cli("batch_balance.py", bank, ledger, "--out", out)
    witnesses = rows(out / "witnesses.csv")
    assert {r["posting_id"] for r in witnesses} == {"'-01", "''-01", "other"}
    assert {r["bank_id"] for r in witnesses} == {"'=BANK", "''=BANK", "OTHER"}
    assert {r["account"] for r in witnesses} == {"'@venue", "''@venue"}
    assert {r["bank_id"] for r in rows(out / "decisions.csv")} == {"'=BANK", "''=BANK", "OTHER"}
    assert {r["differs_for_bank"] for r in witnesses if r["witness"] != "primary"} == {"'=BANK", "''=BANK"}
    lock = tmp / "escaped-lock"
    cli("export_locks.py", out / "review.json", bank, ledger, "--component", 1,
        "--witness", "alternative-1", "--out", lock)
    assert {r["posting_id"] for r in rows(lock / "locks.csv")} == {"'-01", "''-01"}
    receipt = json.loads((lock / "receipt.json").read_text())
    assert set(receipt["allocation"]) == {"=BANK", "'=BANK"}
    replay = tmp / "escaped-replay"
    cli("batch_balance.py", bank, ledger, "--out", replay, "--locks", lock / "locks.csv")
    assert json.loads((replay / "review.json").read_text())["locks"] == receipt["allocation"]
    corrupted = tmp / "invalid-locks.csv"
    corrupted.write_text("bank_id,posting_id,id_encoding\n=BANK,-01,apostrophe-v1\n")
    result = cli("batch_balance.py", bank, ledger, "--out", tmp / "invalid", "--locks", corrupted, code=2)
    assert "malformed" in result.stderr and not (tmp / "invalid").exists()
    # With two $25 lines and one $25 posting, one chosen witness leaves a bank empty.
    data(ledger, [("-01", "@venue")])
    mixed = tmp / "mixed"
    cli("batch_balance.py", bank, ledger, "--out", mixed)
    cut = tmp / "mixed-decision"
    cli("export_locks.py", mixed / "review.json", bank, ledger, "--component", 1,
        "--witness", "alternative-1", "--out", cut)
    receipt = json.loads((cut / "receipt.json").read_text())
    assert set(receipt["selected_replay_status"].values()) == {"locked", "unmatched"}
