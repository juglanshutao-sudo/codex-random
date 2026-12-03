"""Executable counterexample for the sign-off model; hand-checked data."""
import json

people = [
    {"id": "LC-A", "name": "Lin Che", "roles": ["Investigation"]},
    {"id": "LC-B", "name": "Lin Che", "roles": ["Investigation"]},
]
by_name = {p["name"]: p for p in people}
snapshots = {p["id"]: frozenset(p["roles"]) for p in people}
people[0]["roles"].append("Writing – review & editing")
pending = [p["id"] for p in people if set(p["roles"]) != snapshots[p["id"]]]
investigators = [p["id"] for p in people if "Investigation" in p["roles"]]
assert len(by_name) == 1 and pending == ["LC-A"] and investigators == ["LC-A", "LC-B"]
print(json.dumps(dict(by_name_count=len(by_name), stable_id_count=len(snapshots),
                      stale=pending, investigation=investigators), indent=2))
