"""Run from any checkout. Pass the path to the exact project tree to inspect."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


project = Path(sys.argv[1]).resolve()


def run(args):
    args = list(map(str, args))
    print("$", " ".join(args))
    result = subprocess.run(args, capture_output=True, text=True)
    print(result.stdout, end="")
    print(result.stderr, end="")
    print("exit", result.returncode)
    return result


with tempfile.TemporaryDirectory() as storage:
    repo = Path(storage) / "fixture"
    run(["git", "--version"])
    run([sys.executable, "-B", project / "examples/make_repo.py", repo]).check_returncode()
    maps = [project / "examples" / (side + ".mailmap") for side in ["before", "after"]]
    def report(rev):
        return run([sys.executable, "-B", project / "run.py", "--repo", repo, "--rev", rev,
                    "--before", maps[0], "--after", maps[1], "--json"])
    data = json.loads(report("r1..r2").stdout)
    for side, rules in zip(["before", "after"], maps):
        git = ["git", "-C", repo, "-c", f"mailmap.file={rules}"]
        short = run([*git, "shortlog", "-sne", "r1..r2"])
        counts = {name: int(count) for count, name in
                  [line.strip().split("\t", 1) for line in short.stdout.splitlines()]}
        assert counts == {x["identity"]: x[side] for x in data["counts"] if x[side]}
        for flow in data["flows"]:
            native = run([*git, "show", "-s", "--format=%aN <%aE>", flow["witness"]])
            assert native.stdout.strip() == flow[side]
    empty = json.loads(report("r1..r1").stdout)
    assert empty["commits"] == 0
    assert report("no-such-tag").returncode == 2
    run(["git", "-C", repo, "cat-file", "-t", "r2^{tree}"])
    run(["git", "-C", repo, "rev-parse", "--verify", "r2^{tree}^{commit}"])
    print("noncommit return code", report("r2^{tree}").returncode)
