"""Scenario language, replay and validated portable checkpoints."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from engine import Broadcast
from oracle import audit


class Invalid(ValueError):
    pass


def object_fields(obj, keys, label):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise Invalid(f"{label}: expected fields {', '.join(keys)}")


def unique_object(pairs):
    obj = {}
    for key, val in pairs:
        if key in obj:
            raise Invalid(f"duplicate JSON key {key!r}")
        obj[key] = val
    return obj


def bad_number(value):
    raise Invalid(f"invalid JSON number {value}")


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"),
                          object_pairs_hook=unique_object, parse_constant=bad_number)
    except (ValueError, UnicodeError, OSError) as exc:
        raise Invalid(f"{path}: {exc}") from exc


def names_checked(names):
    if not isinstance(names, list) or not names:
        raise Invalid("nodes: expected a nonempty list")
    if any(not isinstance(n, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", n)
           for n in names):
        raise Invalid("nodes: expected ASCII names starting with a letter, length 1..32")
    if len(names) != len(set(names)):
        raise Invalid("nodes: repeated name")
    return names


def steps_checked(obj, keys):
    object_fields(obj, keys, "scenario")
    if not isinstance(obj["steps"], list):
        raise Invalid("steps: expected a list")
    return obj["steps"]


class Lab:
    def __init__(self, names):
        self.net = Broadcast(names_checked(names))
        self.down = set()
        self.history = []

    def node(self, name):
        if not isinstance(name, str) or name not in self.net.nodes:
            raise Invalid(f"unknown node {name!r}")
        return name

    def held(self, name):
        node = self.net.nodes[name]
        return [{"id": mid, "missing": self.net.missing(node, msg)}
                for mid, msg in node.held.items()]

    def state(self):
        return {
            "order": list(self.net.names),
            "nodes": {name: {"clock": node.clock.copy(), "log": node.log.copy(),
                             "held": self.held(name)}
                      for name, node in self.net.nodes.items()},
            "messages": {m.id: {"text": m.text, "stamp": list(m.stamp)}
                         for m in self.net.messages.values()},
            "down": [list(pair) for pair in sorted(self.down)],
        }

    def apply(self, step, *, capture=True):
        number = len(self.history) + 1
        try:
            frame = self._apply(step, capture)
        except Invalid as exc:
            raise Invalid(f"step {number}: {exc}") from exc
        self.history.append(step)
        return {"step": number, **frame} if capture else None

    def _apply(self, step, capture):
        if not isinstance(step, dict) or not isinstance(step.get("op"), str):
            raise Invalid("expected operation object with string op")
        op = step["op"]
        if op in ("cut", "heal"):
            object_fields(step, ["op", "a", "b"], op)
            pair = tuple(sorted(self.node(step[k]) for k in ("a", "b")))
            if pair[0] == pair[1]:
                raise Invalid("link must connect distinct nodes")
            if op == "cut":
                self.down.add(pair)
            else:
                self.down.discard(pair)
            return {"op": op, "link": list(pair),
                    "status": "link-down" if op == "cut" else "link-up"}
        if op == "post":
            object_fields(step, ["op", "at", "text"], op)
            name = self.node(step["at"])
            body = step["text"]
            if not isinstance(body, str):
                raise Invalid("post text must be a string")
            try:
                body.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise Invalid("post text must contain Unicode scalar values") from exc
            msg = self.net.post(name, body)
            status, delivered = "posted", [msg.id]
        elif op == "arrive":
            object_fields(step, ["op", "at", "id"], op)
            name = self.node(step["at"])
            mid = step["id"]
            if not isinstance(mid, str) or mid not in self.net.messages:
                raise Invalid(f"unknown message {mid!r}")
            msg = self.net.messages[mid]
            if tuple(sorted([name, msg.sender])) in self.down:
                status, delivered = "link-down", []
            else:
                status, delivered = self.net.receive(name, msg)
        else:
            raise Invalid(f"unknown operation {op!r}")
        if not capture:
            return None
        return {"op": op, "at": name, "id": msg.id, "status": status,
                "stamp": list(msg.stamp), "delivered": delivered,
                "clock": self.net.nodes[name].clock.copy(), "held": self.held(name)}


def load_scenario(obj, until=None):
    steps = steps_checked(obj, ["nodes", "steps"])
    if until is not None and not 0 <= until <= len(steps):
        raise Invalid(f"--until must be between 0 and {len(steps)}")
    lab = Lab(obj["nodes"])
    frames = [lab.apply(step) for step in steps[:until]]
    return lab, frames


def digest(data):
    encoded = json.dumps(data, ensure_ascii=True, sort_keys=True,
                         separators=(",", ":")).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def snapshot(lab):
    payload = {"format": "causal-post/1",
               "scenario": {"nodes": list(lab.net.names), "steps": lab.history},
               "state": lab.state()}
    return {**payload, "sha256": digest(payload)}


def restore(data):
    object_fields(data, ["format", "scenario", "state", "sha256"], "checkpoint")
    if data["format"] != "causal-post/1":
        raise Invalid("unsupported checkpoint format")
    payload = {k: v for k, v in data.items() if k != "sha256"}
    if data["sha256"] != digest(payload):
        raise Invalid("checkpoint digest mismatch")
    scenario = data["scenario"]
    steps = steps_checked(scenario, ["nodes", "steps"])
    lab = Lab(scenario["nodes"])
    for step in steps:
        lab.apply(step, capture=False)
    # Compare canonical representations so JSON true is distinct from 1.
    if digest(lab.state()) != digest(data["state"]):
        raise Invalid("checkpoint state differs from replay")
    return lab


def write_snapshot(path, lab):
    path = Path(path)
    handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix="." + path.name + ".", delete=False)
    try:
        with handle:
            json.dump(snapshot(lab), handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(handle.name, path)
    finally:
        Path(handle.name).unlink(missing_ok=True)


def report(lab, frames):
    result = audit(lab.net)
    if not result["ok"]:
        raise Invalid("oracle violation: " + " | ".join(result["violations"]))
    return {"trace": frames, "state": lab.state(), "oracle": result}
