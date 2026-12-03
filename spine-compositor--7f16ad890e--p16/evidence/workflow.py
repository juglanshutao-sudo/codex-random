"""Exercise the CLI as a writer and as the reader of a mailed score."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


def run(cwd, *args, succeeds=True):
    p = subprocess.run([sys.executable, str(ROOT/"spine.py"), *args], cwd=cwd,
                       capture_output=True, text=True)
    assert (p.returncode == 0) == succeeds, (args, p.stdout, p.stderr)
    return p.stdout if succeeds else p.stderr.strip()


with TemporaryDirectory() as d:
    work = Path(d)
    src = work/"ledger.txt"
    src.write_bytes((EX/"night-ledger.txt").read_bytes())
    poem = run(work, "compose", src, "LANTERN", "score.json", "--edition", "3368",
               "--title", "Soundings")
    assert poem == run(work, "read", "score.json")
    assert "L1 C14" in run(work, "verify", "score.json", "--source", src)
    run(work, "export", "score.json", "print.txt")
    assert poem == (work/"print.txt").read_text()
    run(work, "export", "score.json", "print.txt", succeeds=False)
    assert "92  tiN" in run(work, "choices", "score.json", "3")
    revised = run(work, "revise", "score.json", "3", "92", "revised.json")
    assert "tiN" in revised and "riNgs" not in revised
    assert "riNgs" in run(work, "read", "score.json")
    run(work, "verify", "revised.json")
    run(work, "revise", "score.json", "3", "72", "illegal.json", succeeds=False)
    assert not (work/"illegal.json").exists()
    src.rename(work/"moved.txt")
    assert poem == run(work, "read", "score.json")
    tamper = json.loads((work/"score.json").read_text())
    tamper["lines"][2]["anchor"] += 1
    (work/"damaged.json").write_text(json.dumps(tamper))
    print(run(work, "verify", "damaged.json", succeeds=False))
    (work/"other.txt").write_text("amended")
    print(run(work, "verify", "score.json", "--source", "other.txt", succeeds=False))
    (work/"short.txt").write_bytes("灯 🌊\r\na ab\r\n".encode())
    run(work, "compose", "short.txt", "ab", "half.json", "--rule", "50")
    assert "L2 C1" in run(work, "verify", "half.json")
    print(run(work, "compose", "short.txt", "ab", "full.json", "--rule", "100", succeeds=False))
    assert not (work/"full.json").exists()
    print(run(work, "compose", "short.txt", "Az", "none.json", succeeds=False))
    print("PASS: compose / choose and revise one line / reopen without source / interval audit / export / refuse overwrite / corruption / Unicode offsets with CRLF / no solution.")
