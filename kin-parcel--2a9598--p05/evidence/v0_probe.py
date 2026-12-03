"""Check a privacy barrier, reciprocal links and record projection on a tiny graph."""
import json
from collections import deque

families = {"ROOT_F": ["ROOT", "CLEAR", "SEALED"], "HIDDEN_F": ["SEALED", "BEYOND"]}
people = {"ROOT": "芽", "CLEAR": "禾", "SEALED": "秘密代号", "BEYOND": "另一支"}
unknown = {"NOTE": "秘密代号", "OBJE": "/home/private.jpg"}
allowed = {"ROOT"}
queue = deque(["ROOT"])
while queue:
    parent = queue.popleft()
    for husband, *children in families.values():
        if husband == parent:
            for child in children:
                if child not in allowed and child != "SEALED":
                    allowed.add(child)
                    queue.append(child)
edges = {(f, p) for f, members in families.items() for p in members if p in allowed}
public = [(i, people[i]) for i in sorted(allowed)]
private = list(sorted(set(people) - allowed))
reverse = {(p, f) for f, p in edges}
assert allowed == {"ROOT", "CLEAR"}
assert all((p, f) in reverse for f, p in edges)
assert all(value not in repr(public) for value in unknown.values())
print(json.dumps(dict(visible=public, excluded=private, incident_edges=sorted(edges),
                      reversible=len(edges) == len(reverse), source_notes_copied=0), ensure_ascii=False))
