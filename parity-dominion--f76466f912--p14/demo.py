"""Use the public CLI to compare two independent one-edit experiments."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
CMD = [sys.executable, "-B", str(ROOT / "dominion.py")]


def run(*args, exit_code=0):
    proc = subprocess.run(CMD + list(map(str, args)), capture_output=True, text=True)
    if proc.returncode != exit_code:
        raise RuntimeError(proc.stderr or proc.stdout or f"exit {proc.returncode}")
    return proc.stdout


def main():
    original = ROOT / "examples/handshake.pg"
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for label, edit in (("original", []), ("priority(3): 4 -> 5", ["--priority", "3", "5"]),
                            ("edge(1): 3 -> 5", ["--edge", "1", "3", "5"])):
            game = original
            if edit:
                game = folder / "edited.pg"
                game.write_text(run("edit", original, *edit))
            cert = folder / "strategy.sol"
            cert.write_text(run("solve", game))
            result = json.loads(run("check", game, cert))
            print(f"{label:24} Even {result['even']}   Odd {result['odd']}")
        print("tampered strategy:", run("check", original, ROOT/"examples/bad-policy.sol", exit_code=1).strip())
        for start, pairs in [(0, []), (0, [(1, 2), (2, 1)]), (2, [(1, 2), (2, 4)]),
                             (6, [])]:
            args = [item for v, w in pairs for item in ("--move", v, w)]
            saved = folder / "play.json"
            saved.write_text(run("play", original, ROOT/"examples/handshake.sol", "--start", start, *args))
            play = json.loads(saved.read_text())
            audited = json.loads(run("audit-play", original, ROOT/"examples/handshake.sol", saved))
            print(f"play start={start}, overrides={pairs}: {play['prefix']} + {play['cycle']}*"
                  f"  peak={audited['max_priority']} winner={audited['winner']}"
                  f" certified={audited['certified_winner']} audit={audited['valid']}")



if __name__ == "__main__":
    main()
