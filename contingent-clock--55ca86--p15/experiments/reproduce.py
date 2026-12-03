"""Re-run all deterministic evidence and public CLI entry points in fresh processes."""
from pathlib import Path
import tempfile
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    return subprocess.run([sys.executable, "-B", *map(str,args)], cwd=ROOT,
                          capture_output=True, check=True).stdout


def compare(label, a, b):
    assert a == b, label
    print(label, "OK")


with tempfile.TemporaryDirectory() as d:
    graph = Path(d)/"show.graph.json"
    run(["clock.py","compact","examples/after.json","demo/after.policy.json","--out",graph])
    compare("re-export graph", graph.read_bytes(), (ROOT/"demo/after.graph.json").read_bytes())
    for args, known in [
        (["iterations/v0/probe.py"], "evidence/v0/probe.json"),
        (["experiments/verify.py"], "evidence/v1/trials.json"),
        (["experiments/boundaries.py"], "evidence/v1/boundaries.jsonl"),
        (["experiments/counter_checks.py"], "evidence/v2/certificates.json"),
        (["experiments/replay_budget.py"], "evidence/v2/reviewer_after.json"),
        (["experiments/scale.py"], "evidence/v3/scale.json"),
        (["clock.py","verify-counter","examples/before.json","demo/before.counter.json"], "demo/v3/negative-reopened.json"),
        (["clock.py","replay","examples/after.json",graph,"--all"], "demo/v3/after-graph-runs.json"),
        (["clock.py","dispatch","examples/after.json",graph,"--observations","demo/ready4.jsonl"], "demo/v3/graph-live.jsonl"),
    ]:
        compare(known, run(args), (ROOT/known).read_bytes())
    p = subprocess.run([sys.executable,"-B","clock.py","dispatch","examples/after.json",graph,"--interactive"],
                       cwd=ROOT, input=b"\n\n\n\nReady\n\n\n\n", capture_output=True,check=True)
    compare("interactive graph dispatch",p.stdout,(ROOT/"demo/ready4.output.jsonl").read_bytes())
