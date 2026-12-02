"""Compare full ledger retrieval and focused loop provenance on the same input."""
from pathlib import Path
import json
import subprocess
import sys

project = Path(__file__).resolve().parents[1]
original = (project / "examples/provenance.k").read_bytes()


def run(data, *args):
    return subprocess.check_output([sys.executable, "-B", str(project/"loopledger.py"), "-", *args],
                                   input=data)


for noise in (0, 40, 200):
    data = original + b"tuck + b99 A\ndrop b99\n" * noise
    whole = run(data)
    focused = run(data, "--loop", "4")
    graph = {node["id"]:node for node in json.loads(whole)["loops"]}
    trace = json.loads(focused)["trace"]
    # Independently verified, hand-labelled witness for this exact fixture.
    assert trace["ancestors"] == [1, 2, 3]
    assert trace["successor_chain"] == [4, 7]
    assert trace["terminal"] == {"status":"dropped", "id":7, "needle":"f0"}
    assert trace["loops"] == [graph[n] for n in (1, 2, 3, 4, 7)]
    assert [r["line"] for r in trace["sources"]] == [3, 4, 5, 6, 7, 8, 11, 12, 14, 15]
    print(json.dumps(dict(unrelated_tuck_drop_pairs=noise, full_bytes=len(whole), query_bytes=len(focused),
                          full_loops=len(graph), returned_loops=len(trace["loops"]), witness_lines=len(trace["sources"]))))
