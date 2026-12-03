"""Rebuild the final reading copy through the public editing commands."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


def cli(work, *args, ok=True):
    p = subprocess.run([sys.executable, str(ROOT / "spine.py"), *args], cwd=work,
                       text=True, capture_output=True)
    assert (p.returncode == 0) == ok, (args, p.stdout, p.stderr)
    return p.stdout if ok else p.stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save-demo", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        current = EX / "night.score.json"
        additions = [(1, 0), (1, 6), (2, 37), (2, 41), (3, 104), (4, 134),
                     (5, 159), (6, 243), (6, 253), (7, 298), (7, 309),
                     (7, 313), (7, 319), (7, 322), (7, 326)]
        for n, (line, offset) in enumerate(additions):
            out = work / f"edit-{n}.json"
            cli(work, "wing", current, str(line), str(offset), out)
            current = out
        poem = cli(work, "read", current)
        assert "he peNcils the depth of the river" in poem
        notes = cli(work, "verify", current, "--source", EX / "night-ledger.txt")
        assert notes.count(" wing  ") == len(additions)
        cli(work, "export", current, "proof.txt", "--notes")
        assert (work / "proof.txt").read_text() == poem + "\n" + notes
        print(poem)
        # Reader can remove a wing, keep the original and revise the central word.
        cli(work, "wing", current, "3", "104", "trimmed.json", "--remove")
        assert "riNgs from" not in cli(work, "read", "trimmed.json")
        assert "riNgs from" in cli(work, "read", current)
        cli(work, "revise", current, "3", "92", "tin.json")
        assert "tiN from" in cli(work, "read", "tin.json")
        assert "104  right from" in cli(work, "wings", "tin.json", "3")
        cli(work, "wing", current, "3", "104", "dupe.json", ok=False)
        cli(work, "wing", current, "4", "104", "overlap.json", ok=False)
        assert not (work / "overlap.json").exists()
        # Same source and marked letters; the previous A is forbidden only at 100%.
        (work / "words.txt").write_text("a ash bulb")
        for rule in ("50", "100"):
            path = f"bare{rule}.json"
            cli(work, "compose", "words.txt", "ab", path, "--rule", rule)
            options = cli(work, "wings", path, "1")
            assert ("ash" in options) == (rule == "50")
            cli(work, "wing", path, "1", "2", f"ash{rule}.json", ok=(rule == "50"))
        assert "' ash' + ''  excludes b" in cli(work, "verify", "ash50.json")
        corrupted = json.loads((work / "ash50.json").read_text())
        corrupted["rule"] = 100
        (work / "corrupt.json").write_text(json.dumps(corrupted))
        print(cli(work, "verify", "corrupt.json", ok=False).strip())
        corrupted["lines"][0]["wings"] = [3]
        (work / "corrupt.json").write_text(json.dumps(corrupted))
        print(cli(work, "read", "corrupt.json", ok=False).strip())
        if args.save_demo:
            for name, content in (("wing-score.json", current.read_bytes()),
                                  ("wing-proof.txt", (work / "proof.txt").read_bytes())):
                with (EX / name).open("xb") as f:
                    f.write(content)
        else:
            assert (EX / "wing-score.json").read_bytes() == current.read_bytes()
            assert (EX / "wing-proof.txt").read_bytes() == (work / "proof.txt").read_bytes()
        print("PASS: 15 sourced wings; edit, trim, revise center, reopen, export, interval proof, duplicate/overlap rejection, both rules, forged offset rejection.")


if __name__ == "__main__":
    main()
