"""Replay the independent reviewer's four receipts and a closing-desk handover."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from demo import HERE, SAMPLES


def run(work):
    ledger = work / "archive.sqlite"
    sender = "field-office"
    group = "FIELD-84"
    def call(*args, code=0, owner=sender):
        command = [sys.executable, "-B", str(HERE / "accession.py"),
                   "--ledger", str(ledger), "--sender", owner, *map(str, args)]
        process = subprocess.run(command, capture_output=True, text=True)
        if process.returncode != code:
            raise RuntimeError(process.stdout + process.stderr)
        return json.loads(process.stdout or process.stderr)

    two = SAMPLES / "field-notes-02"
    one = SAMPLES / "field-notes-01"
    # Same-length damage, then a validly repacked conflicting first bag.
    disputed = shutil.copytree(one, work / "disputed")
    data = disputed / "data/register.csv"
    original = data.read_bytes()
    data.write_bytes(bytes([original[0] ^ 1]) + original[1:])
    invalid = call("receive", disputed, code=2)
    assert not ledger.exists()
    call("receive", two)
    call("receive", one)
    fixes = hashlib.sha256(data.read_bytes()).hexdigest()
    (disputed / "manifest-sha256.txt").write_text(f"{fixes}  data/register.csv\n")
    (disputed / "tagmanifest-sha256.txt").unlink()
    conflict = call("receive", disputed, code=3)
    call("receive", one)
    held = call("history", group)
    assert held["unresolved_conflict_receipts"] == [3] and held["receipt_count"] == 4
    closing = work / "FIELD-84-closing.json"
    blocked = call("export", group, "--out", closing, code=2)
    assert not closing.exists()
    args = ("settle", group, str(conflict["receipt"]), "--operator", "reading-room-desk",
            "--reason", "Case FN-141. Depositor verified original register; repackage was sent in error.")
    decision = call(*args)
    retry = call(*args)
    cleared = call("history", group)
    assert held["events"] == cleared["events"] and cleared["state"] == "complete"

    new = shutil.copytree(one, work / "coast")
    (new / "tagmanifest-sha256.txt").unlink()
    info = new / "bag-info.txt"
    info.write_text(info.read_text().replace(group, "COAST-85"))
    call("receive", new)
    call("receive", two, owner="other-office")
    listing = call("inventory")
    assert [row["group"] for row in listing["groups"]] == ["COAST-85", group]
    exported = call("export", group, "--out", closing)
    archive = json.loads(closing.read_bytes())
    assert archive["events"] == held["events"] and archive["settlements"] == cleared["settlements"]
    assert hashlib.sha256(closing.read_bytes()).hexdigest() == exported["sha256"]
    duplicate = call("export", group, "--out", closing, code=2)
    exported["output"] = closing.name
    return dict(invalid=invalid, pre_settlement_receipts=[
        {k: row[k] for k in ("id", "decision", "ordinal", "fingerprint")} for row in held["events"]],
        export_while_held=blocked, settlement=decision["settlement"], retry=retry["outcome"],
        preserved_receipts=cleared["receipt_count"], unresolved_after=cleared["unresolved_conflict_receipts"],
        settled_after=cleared["settled_conflict_receipts"], inventory=listing, exported=exported,
        second_export_refused=duplicate["error"].replace(str(work) + "/", "")), archive


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        report, _ = run(Path(d))
        print(json.dumps(report, indent=2))
