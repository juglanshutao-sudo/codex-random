"""Reproduce then verify the CLI edit/save/reopen regression across Unicode labels."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arena import read_game


def main():
    cmd = [sys.executable, "-B", str(ROOT/"dominion.py")]
    success = True
    with TemporaryDirectory(dir=ROOT) as working:
        root = Path(working)
        for code in (0x85, 0x2028, 0x2029, 0xA, 0xD, 0xB, 0x1C, 0x1F, 0x1F451):
            label = "确认" + chr(code) + "等待"
            for escaped in ((True, False) if code in (0x85, 0x2028, 0x2029) else (True,)):
                original = root/"before.pg"
                edited = root/"after.pg"
                cert = root/"after.sol"
                original.write_text("parity 0;\n0 0 0 0 " + json.dumps(label, ensure_ascii=escaped)
                                    + ";\n", encoding="utf-8")
                before = subprocess.run(cmd + ["solve", original], capture_output=True)
                edit = subprocess.run(cmd + ["edit", original, "--priority", "0", "1"], capture_output=True)
                edited.write_bytes(edit.stdout)
                after = subprocess.run(cmd + ["solve", edited], capture_output=True)
                cert.write_bytes(after.stdout)
                check = subprocess.run(cmd + ["check", edited, cert], capture_output=True)
                preserved = check.returncode == 0 and read_game(edited.read_text(encoding="utf-8"))[0].label == label
                result = [p.returncode for p in (before, edit, after, check)]
                accepted = result == [0, 0, 0, 0] and preserved and json.loads(check.stdout)["odd"] == [0]
                success &= accepted
                print(f"U+{code:04X} {'escaped' if escaped else 'literal'}"
                      f" solve/edit/reopen/check={result} label_preserved={preserved}")
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
