"""Probe the exact-at-boundary and just-missed fetch conditions before the full model."""
import json

def probe(slots, source, destination, extra):
    head = source
    for _ in range(1 + extra):
        head = (head + 1) % slots
    ready = head
    waited = 0
    while head != destination:
        head = (head + 1) % slots
        waited += 1
    return [slots, source, destination, extra, ready, waited]

cases = [(4, 0, 1, 1, 3), (4, 0, 2, 1, 0), (4, 0, 0, 0, 3),
         (4, 0, 0, 3, 0), (4, 3, 1, 5, 0), (8, 0, 1, 1, 7)]
observed = [probe(*c[:4]) for c in cases]
assert [r[-1] for r in observed] == [c[-1] for c in cases]
print(json.dumps({"columns":["slots","source","dest","extra","ready","wait"],
                  "cases":observed}, indent=2))
