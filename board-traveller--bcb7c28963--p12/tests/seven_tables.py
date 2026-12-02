"""Reproduce the independent reviewer's seven-table oracle against the CLI."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from acceptance import invoke

data = Path(__file__).with_name("seven")
plan, scores = data/"movement.csv", data/"results.csv"
# Signed raw score, both MPs, then each direction's competition rank.
oracle = [(450,6,0,1,7), (420,4.5,1.5,2,5), (420,4.5,1.5,2,5),
          (170,3,3,4,4), (50,2,4,5,3), (-50,1,5,6,2), (-100,0,6,7,1)]
with TemporaryDirectory() as tmp:
    dest = Path(tmp)/"reviewed.json"
    result = invoke("score", plan, scores, "--out", dest)
    assert result.returncode == 0, result.stderr
    snapshot = dest.read_bytes()
    report = json.loads(snapshot)
    assert report["plan_sha256"] == sha256(plan.read_bytes()).hexdigest()
    assert report["results_sha256"] == sha256(scores.read_bytes()).hexdigest()
    session, = report["sessions"]
    ranks = {side: {p["pair"]:p["rank"] for p in session[side]["pairs"]}
             for side in ("ns", "ew")}
    observed = [(r["ns_raw"],r["ns_mp"],r["ew_mp"],ranks["ns"][r["ns"]],ranks["ew"][r["ew"]])
                for r in session["travel"]]
    assert observed == oracle, observed
    for row in observed:
        print(*row)
    bad = Path(tmp)/"bad.csv"
    bad.write_bytes(scores.read_bytes().replace(b"4S,N,11", b"4S,N,14"))
    invalid = invoke("score", plan, bad, "--out", dest)
    assert invalid.returncode == 2 and "0..13" in invalid.stderr
    assert dest.read_bytes() == snapshot
    print("original report after 14-trick rejection:", sha256(snapshot).hexdigest())
