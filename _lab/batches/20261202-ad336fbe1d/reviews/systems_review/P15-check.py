"""Check destination identity by graph traversal against newly generated Bison XML."""
from collections import deque
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

root = Path(sys.argv[1]).resolve()

def mirror(fixture, *args, optimize=False):
    env = os.environ.copy()
    env.pop("PYTHONOPTIMIZE", None)
    argv = [sys.executable] + (["-O"] if optimize else []) + ["-B", str(root / "mirror.py"),
           str(root / "examples" / (fixture + ".json")), *args]
    result = subprocess.run(argv, capture_output=True, text=True, env=env)
    if "--json" not in args:
        print("CLI", *argv[1:], "exit", result.returncode)
        print(result.stdout, result.stderr, sep="", end="")
    return result

def graph_mismatch(ours, reference):
    queue = deque([(0, 0, ())])
    by_ours, by_ref, edges = {}, {}, 0
    while queue:
        src, ref, path = queue.popleft()
        if src in by_ours or ref in by_ref:
            if by_ours.get(src) != ref or by_ref.get(ref) != src:
                return {"mismatch": "non-bijective targets", "path": path, "state": (src, ref)}
            continue
        by_ours[src], by_ref[ref] = ref, src
        outgoing = ours[src]["goto_and_shift"]
        if outgoing.keys() != reference[ref].keys():
            return {"mismatch": "edge labels", "path": path, "ours": sorted(outgoing),
                    "bison": sorted(reference[ref])}
        for label, dest in outgoing.items():
            edges += 1
            queue.append((dest, reference[ref][label], path + (label,)))
    return {"reached": len(by_ours), "edges": edges, "ours_nodes": len(ours),
            "bison_nodes_minus_final_eof": len(reference)-1}

with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    for fixture in ("arithmetic", "classic", "dangling", "nullable"):
        for optimize in (False, True):
            doc = json.loads(mirror(fixture, "--json", optimize=optimize).stdout)
            for mode, engine in (("canonical", "canonical-lr"), ("lalr", "lalr")):
                xml = tmp / "states.xml"
                grammar = root / "evidence" / "bison" / (fixture + "-" + engine) / "grammar.y"
                subprocess.run(["bison", "-Dlr.type="+engine, "--xml="+str(xml),
                                "-o", str(tmp/"parser.c"), str(grammar)], check=True, capture_output=True)
                states = ElementTree.parse(xml).findall(".//automaton/state")
                reference = {int(s.get("number")): {t.get("symbol"): int(t.get("state"))
                             for t in s.findall(".//transition") if t.get("symbol") != "$end"} for s in states}
                print(fixture, "optimize", optimize, mode, graph_mismatch(doc["states"][mode], reference))
    for opt in (False, True):
        mirror("nullable", "--tokens", "a", optimize=opt)
    mirror("nullable", "--tokens", "b", "a")
    mirror("classic", "--tokens", "a", "c", "d")
    mirror("classic", "--max-states", "1")
