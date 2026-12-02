"""Original, deliberately small proof: two kinship links across an undated person."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bounds import Edge, propagate, trace

edges = [Edge("grand", "parent", "birth-family", (4, 14)),
         Edge("parent", "child", "birth-family", (9, 17))]
lower, paths = propagate(edges, {"grand": 1930})
for upper in (1929, 1930, 1940):
    origin, path = trace("child", paths)
    verdict = "conflict" if lower["child"] > upper else "feasible"
    print(f"lower={lower['child']} upper={upper} {verdict} "
          f"via {origin} -> " + " -> ".join(edge.right for edge in path))
    assert (verdict == "conflict") == (upper < 1930)
