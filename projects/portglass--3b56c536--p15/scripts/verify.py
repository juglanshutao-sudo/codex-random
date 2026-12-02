"""Offline release verification. Node executes the actual game engine."""
from pathlib import Path
from collections import Counter
import subprocess
import json
import sys

sys.dont_write_bytecode = True
from probe import signatures

ROOT = Path(__file__).resolve().parents[1]

def run(*command, data=None):
    return subprocess.run(command, cwd=ROOT, input=data, capture_output=True, text=True, check=True).stdout

def verify():
    evidence = ROOT/"evidence"
    assert json.loads(run(sys.executable, "scripts/probe.py")) == json.loads((evidence/"v0.json").read_text())
    audit = json.loads(run("node", "scripts/audit.cjs"))
    assert audit == json.loads((evidence/"trials.json").read_text()), "Stored trials differ from live audit"
    all_count = 0
    for i, chamber in enumerate(audit):
        independent = dict(signatures(chamber["rows"]))
        trials = chamber["trials"]
        assert len(trials) == len(independent) == len({trial["layout"] for trial in trials})
        for trial in trials:
            assert tuple(trial["signature"]) == independent[trial["layout"]], trial["layout"]
        counts = Counter(independent.values())
        minimax = sum(len(t["minimax"]) for t in trials) / len(trials)
        first = sum(len(t["firstInformative"]) for t in trials) / len(trials)
        print(f'{i+1}. {chamber["name"]}: {len(trials)} assignments, {len(counts)} boundary patterns, '
              f'{chamber["states"]} independently ranked survivor sets. Mean queries {minimax:.3f} minimax / {first:.3f} first informative.')
        all_count += len(trials)
    for sample, chamber in [("first-light", "1"), ("vanishing-point", "4")]:
        commands = (evidence/f"{sample}.commands").read_text()
        assert run("node", "cli.cjs", chamber, data=commands) == (evidence/f"{sample}.txt").read_text()
    failing = subprocess.run(["node", "cli.cjs", "--file", str(evidence/"invalid-chamber.json")],
                             cwd=ROOT, capture_output=True, text=True)
    assert failing.returncode == 1 and "rectangular" in failing.stderr
    print(f"PASS: {all_count} complete port maps match the independent graph oracle. Both CLI transcripts reproduce.")

if __name__ == "__main__":
    verify()
