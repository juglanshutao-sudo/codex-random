"""Exhaustive three-vertex graphs, two directions of history, forgery injection, reopened CLI exports."""
import copy
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import json

from check_proofs import validate
from engine import Stream
from experiment import REACH, expected

HERE = Path(__file__).parent


def graphs():
    edges = [(a, b) for a in 'abc' for b in 'abc']
    stream = Stream(REACH, check=True, proofs=True)
    gray = [i ^ (i >> 1) for i in range(512)]
    states = gray + gray[-2::-1]
    before = 0
    for t, bits in enumerate(states):
        for i, edge in enumerate(edges):
            if (bits ^ before) & (1 << i):
                stream.update(t, "dep", list(edge), 1 if bits & (1 << i) else -1)
        stream.advance(t + 1)
        before = bits
    empty, grounded, nodes = 0, 0, 0
    # Query old times after ingesting the full stream. The traversal truth uses only graph edges.
    for t in reversed(range(len(states))):
        selected = {e for i, e in enumerate(edges) if states[t] & (1 << i)}
        truth = expected(selected)
        assert set(stream.snapshot(t)) == truth
        counts = {("dep", e): 1 for e in selected}
        tables = {"dep": selected, "depends": {row for _, row in truth}}
        for target in edges:
            cert = stream.explain(t, "depends", target)
            validate(REACH, cert, counts, tables)
            empty += not cert["present"]
            grounded += cert["present"]
            nodes += len(cert["nodes"])
    print(json.dumps({"test": "gray_code_three_vertices_including_loops", "distinct_graphs": len(gray),
                      "historical_versions": len(states), "closed_last_frontier": stream.frontier,
                      "present": grounded, "absent": empty, "checked_nodes": nodes}))


def forgery():
    s = Stream(REACH, proofs=True)
    edges = {("a", "b"), ("b", "c")}
    for edge in edges:
        s.update(0, "dep", list(edge), 1)
    s.advance(1)
    counts = {("dep", e): 1 for e in edges}
    tables = {"depends": {row for _, row in expected(edges)}}
    original = s.explain(0, "depends", ["a", "c"])
    for kind in ("stale_leaf", "circular_reference", "changed_head", "false_absence"):
        cert = copy.deepcopy(original)
        if kind == "stale_leaf":
            cert["nodes"][0]["fact"] = ["dep", ["a", "z"]]
        if kind == "circular_reference":
            cert["nodes"][-1]["premises"][0] = len(cert["nodes"]) - 1
        if kind == "changed_head":
            cert["nodes"][-1]["fact"] = ["depends", ["a", "b"]]
        if kind == "false_absence":
            cert.update(present=False, nodes=[])
        try:
            validate(REACH, cert, counts, tables)
        except ValueError as exc:
            print(json.dumps({"test": kind, "rejected": str(exc)}))
        else:
            raise AssertionError(f"accepted forged certificate {kind}")


def run_exports():
    with TemporaryDirectory() as d:
        for filename, args in [
            ("stream", ["--explain", "0", "depends", '["app","core"]', "--explain", "2", "depends", '["app","core"]',
                        "--explain", "3", "depends", '["app","core"]']),
            ("stdlib", ["--explain", "0", "depends", '["tarfile","functools"]']),
        ]:
            rules = HERE / "demo/dependency.dl"
            events = HERE / f"demo/{filename}.jsonl"
            command = [sys.executable, str(HERE/"folio.py"), str(rules), str(events), "--verify", *args]
            material = subprocess.check_output(command)
            export = Path(d) / f"{filename}.jsonl"
            export.write_bytes(material)
            assert export.read_bytes() == subprocess.check_output(command)
            outcome = subprocess.check_output([sys.executable, str(HERE/"check_proofs.py"), str(rules), str(events), str(export)])
            print(json.dumps({"test": "reopen_and_verify", "source": filename, "identical": True,
                              "verification": json.loads(outcome)}))


if __name__ == "__main__":
    graphs()
    forgery()
    run_exports()
