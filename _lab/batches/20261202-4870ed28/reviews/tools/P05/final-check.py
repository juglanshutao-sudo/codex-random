"""Check a large streamed walk against Git, with a V1/V3 comparison."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

new, old = (Path(x).resolve() for x in sys.argv[1:])
bench = new / "evidence/history_bench.py"

def call(args, expected=0):
    result = subprocess.run(list(map(str, args)), capture_output=True)
    print("$", *args, "rc", result.returncode)
    assert result.returncode == expected, result.stderr
    return result.stdout

with tempfile.TemporaryDirectory() as place:
    repo = Path(place) / "bench"
    print(call([sys.executable, "-B", bench, "create", repo, "--size", 40000]).decode())
    readings = []
    for version in [old, new]:
        result = json.loads(call([sys.executable, "-B", bench, "measure", repo,
                                  "--program", version / "run.py"]))
        print(json.dumps(result, sort_keys=True))
        readings.append(result)
    assert readings[0]["outcome_sha256"] == readings[1]["outcome_sha256"]
    git = ["git", "-C", repo]
    entry = [sys.executable, "-B", new / "run.py", "--repo", repo, "--before", repo/"before.mailmap", "--after", repo/"after.mailmap", "--json", "--rev"]
    call([*git, "-c", "user.name=Audit", "-c", "user.email=audit@example.invalid", "tag", "-a", "old", "-m", "sample tag", "HEAD~123"])
    result = json.loads(call([*entry, "old..HEAD"]))
    oids = call([*git, "rev-list", "old..HEAD"])
    assert result["commits"] == oids.count(b"\n") == 123
    assert result["walk_sha256"] == hashlib.sha256(oids).hexdigest()
    print("native revision count", result["commits"], "walk", result["walk_sha256"], "pinned", result["resolved_revisions"])
    for bad in ["old..HEAD^{tree}", "old^{tree}..HEAD"]:
        call([*entry, bad], 2)
