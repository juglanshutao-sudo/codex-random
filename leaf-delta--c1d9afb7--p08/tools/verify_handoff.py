"""Execute a sender/recipient handoff in a temporary directory and print its transcript."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from specimen import CLI, make_trees


def command(work, args, expected):
    result = subprocess.run([sys.executable, "-B", str(CLI), *args], cwd=work,
                            capture_output=True, text=True, timeout=20)
    print("$ leafdelta", " ".join(args))
    print(result.stdout.rstrip() or result.stderr.rstrip())
    print(f"[exit {result.returncode}]")
    if result.returncode != expected:
        raise RuntimeError("unexpected status")
    return result.stdout.strip()


with TemporaryDirectory() as tmp:
    work = Path(tmp)
    source, revised = make_trees(work)
    (work / "sender").mkdir()
    (work / "received").mkdir()
    # Keep the identifier obtained at capture independently of the manifest under test.
    receipt = work / "sender" / "trusted-root.txt"
    receipt.write_text(command(work, ["scan", source.name, "sender/original.json"], 0) + "\n")
    packet = work / "received" / "snapshot.json"
    shutil.copyfile(work / "sender" / "original.json", packet)
    verify = ["verify", "received/snapshot.json", "--root", receipt.read_text().strip()]
    command(work, [*verify, "--tree", source.name], 0)
    command(work, [*verify, "--tree", revised.name], 1)
    command(work, ["scan", revised.name, "received/snapshot.json"], 2)
    command(work, ["scan", revised.name, "received/snapshot.json", "--replace"], 0)
    command(work, verify, 3)
    damaged = json.loads(packet.read_text())
    damaged["objects"][damaged["root"]]["entries"].pop()
    packet.write_text(json.dumps(damaged))
    command(work, verify, 4)
