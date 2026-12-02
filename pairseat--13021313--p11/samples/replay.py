"""Replay the recorded demonstration through separate CLI processes in a temporary session."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
expected = json.loads((ROOT/"samples/completed-audit.json").read_text(encoding="utf-8"))
with tempfile.TemporaryDirectory() as tmp:
    cmd = [sys.executable, "-B", str(ROOT/"pairseat.py"), "--db", str(Path(tmp)/"replay.db")]

    def run(*args, stdin=None):
        return subprocess.run([*cmd, *args], input=stdin, text=True, capture_output=True, check=True).stdout

    print(run("init", str(ROOT/"samples/catalog.csv"), "--question", expected["session"]["question"]), end="")
    print(run("contrast", "diner", "still"), end="")
    for event in expected["events"]:
        if event["kind"] == "undo":
            message = run("undo", str(event["target"]), "--note", event["note"])
        elif event["id"] <= 3:
            pair = json.loads(run("export"))["analysis"]["suggested"]
            assert {pair["a"],pair["b"]} == {event["winner"],event["loser"]}
            selection = "1" if pair["a"] == event["winner"] else "2"
            message = run("choose", "--note", event["note"], stdin=selection+"\n")
        else:
            message = run("vote", event["winner"], event["loser"], "--note", event["note"])
        print(message, end="")
    print(run("rank"), end="")
    print(run("suggest"), end="")
    print(run("contrast", "diner", "park"), end="")
    print(run("contrast", "diner", "still"), end="")
    result = json.loads(run("export"))
    assert result["active_vote_ids"] == expected["active_vote_ids"]
    assert result["analysis"] == expected["analysis"]
    print("Replay matched the archived analysis and active event IDs.")
