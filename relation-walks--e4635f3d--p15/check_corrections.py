"""Black-box editorial benchmark. No imports from the product. Run from any directory."""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXPR = "(^prev)*/editor"


def cli(*args):
    process = subprocess.run([sys.executable, "-B", str(ROOT / "walks.py"), *map(str, args)],
                             cwd=ROOT, check=True, text=True, capture_output=True)
    return json.loads(process.stdout)


def enumeration(graph):
    """Enumerate every simple reverse-prev prefix + final editor edge.

    Every repeated vertex on a pure prev prefix can be excised. Thus a shortest
    accepted walk has a prefix of at most V-1 edges; all ties are enumerated.
    """
    accepted = {}
    pending = [("A", {"A"}, ())]
    while pending:
        at, seen, path = pending.pop()
        for edge in graph["edges"]:
            if edge["label"] == "editor" and edge["from"] == at:
                accepted.setdefault(edge["to"], set()).add(path + ((edge["id"], "+"),))
            if edge["label"] == "prev" and edge["to"] == at and edge["from"] not in seen:
                pending.append((edge["from"], seen | {edge["from"]}, path + ((edge["id"], "-"),)))
    return {node: {p for p in paths if len(p) == min(map(len, paths))}
            for node, paths in accepted.items()}


def fixture():
    edges = [("ab", "B", "prev", "A"), ("bc", "C", "prev", "B"),
             ("bc-cycle", "B", "prev", "C"), ("ac", "C", "prev", "A"),
             ("loop", "A", "prev", "A"), ("x1", "C", "editor", "X"),
             ("x2", "C", "editor", "X"), ("y", "B", "editor", "Y"),
             ("z", "A", "editor", "Z"), ("w", "D", "editor", "W")]
    return {"nodes": [{"id": n} for n in "ABCDWXYZ"],
            "edges": [{"id": k, "from": a, "to": b, "label": label, "source": f"shelf/{k}"}
                      for k, a, label, b in edges]}


def run():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)

        def snapshot(name, data):
            cat, cert = root / (name + ".json"), root / (name + "-cert.json")
            cat.write_text(json.dumps(data), encoding="utf-8")
            result = cli("query", cat, "A", EXPR, "-o", cert, "--json")
            paths = enumeration(data)
            assert set(paths) == {hit["node"] for hit in result["hits"]}
            for hit in result["hits"]:
                witness = tuple((s["edge"], s["direction"]) for s in hit["steps"])
                assert witness in paths[hit["node"]], (name, hit, paths)
            assert cli("replay", cat, cert, "--audit", "--json")["matrix_audited"]
            return cat, cert

        original = fixture()
        cat, cert = snapshot("original", original)
        print("scenario                   min ties(X)   changed endpoints     edited records / after witness users")
        for name, changed, edits in [
            ("identical", [], []),
            ("reorder", [], []),
            ("used-source", [("X", "changed", ["source"])], [("ac", ["X"])]),
            ("unused-source", [], [("x2", [])]),
            ("remove-tied-edge", [("X", "changed", ["route"])], [("x1", [])]),
            ("remove-shortcut", [("X", "changed", ["route"])], [("ac", [])]),
            ("add-edition", [("W", "added", [])], [("cd", ["W"])]),
            ("rename", [("Y", "changed", ["name"])], [("Y", ["Y"])]),
        ]:
            data = copy.deepcopy(original)
            lookup = {e["id"]: e for e in data["edges"]}
            if name == "reorder":
                data["nodes"].reverse()
                data["edges"].reverse()
            elif name in ("used-source", "unused-source"):
                lookup["ac" if name == "used-source" else "x2"]["source"] = "corrected/73"
            elif name in ("remove-tied-edge", "remove-shortcut"):
                key = "x1" if name == "remove-tied-edge" else "ac"
                data["edges"] = [e for e in data["edges"] if e["id"] != key]
            elif name == "add-edition":
                data["edges"].append({"id": "cd", "from": "D", "to": "C", "label": "prev"})
            elif name == "rename":
                next(n for n in data["nodes"] if n["id"] == "Y")["name"] = "Corrected Name"
            new_cat, new_cert = snapshot(name, data)
            # Process reopens both graph files and both saved certificates from disk.
            report = cli("diff", cert, new_cert, "--before-graph", cat, "--after-graph", new_cat, "--report-json")
            assert report["start"] == "A" and report["expression"] == EXPR
            assert report["same_graph"] == (name in ("identical", "reorder"))
            got = [(c["node"], c["change"], c["reasons"]) for c in report["changes"]]
            records = [(c["id"], c["after_hits"]) for c in report["catalogue_edits"]]
            assert got == changed and records == edits, (name, got, records)
            if name in ("used-source", "remove-shortcut", "remove-tied-edge"):
                assert report["catalogue_edits"][0]["before_hits"] == ["X"]
            print(f"{name:24s}   {len(enumeration(data)['X']):>4}       {str(got):32s} {records}")
            if name == "reorder":
                assert cert.read_bytes() == new_cert.read_bytes()
    print("PASS · 8 correction scenarios, 9 fresh query/certificate/audit runs, exhaustive tied minima.")


if __name__ == "__main__":
    run()
