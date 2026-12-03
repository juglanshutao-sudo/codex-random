"""Bounded integer event language and chronological reference interpreter."""
from dataclasses import dataclass
import heapq
import re


class ModelError(ValueError):
    pass


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() or obj.keys() - set(required) - set(optional):
        raise ModelError(f"expected fields {required}, optional {optional}: {obj!r}")


def integer(value, name, low=-10000, high=10000):
    if type(value) is not int or not low <= value <= high:
        raise ModelError(f"{name} must be an integer in [{low}, {high}]")
    return value


def name_ok(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", value)


def definitions(table):
    if not isinstance(table, dict) or not 1 <= len(table) <= 32 or not all(name_ok(k) for k in table):
        raise ModelError("expected 1..32 named definitions")


@dataclass(frozen=True)
class Event:
    time: int
    identity: str
    lp: str
    kind: str
    value: int

    def row(self, before, after):
        return {"t": self.time, "id": self.identity, "lp": self.lp, "kind": self.kind,
                "value": self.value, "before": before, "after": after}


class Model:
    def __init__(self, spec):
        fields(spec, ("horizon", "initial", "rules", "roots"))
        self.horizon = integer(spec["horizon"], "horizon", 0, 128)
        self.initial, self.rules = spec["initial"], spec["rules"]
        definitions(self.initial)
        definitions(self.rules)
        for value in self.initial.values():
            integer(value, "initial state")
        for rule in self.rules.values():
            fields(rule, ("op",), ("send",))
            if rule["op"] not in ("add", "set"):
                raise ModelError("operation must be add or set")
            if "send" in rule:
                send = rule["send"]
                fields(send, ("to", "kind", "delay", "value"), ("at_least",))
                self.address(send["to"], send["kind"])
                integer(send["delay"], "delay", 1, 128)
                if send["value"] not in ("state", "input"):
                    raise ModelError("send value must be state or input")
                if "at_least" in send:
                    integer(send["at_least"], "at_least")
        self.roots = []
        seen = set()
        if not isinstance(spec["roots"], list) or len(spec["roots"]) > 64:
            raise ModelError("expected 0..64 roots")
        for r in spec["roots"]:
            fields(r, ("id", "t", "to", "kind", "value"))
            if not name_ok(r["id"]) or r["id"] in seen:
                raise ModelError("invalid or repeated root id")
            seen.add(r["id"])
            self.address(r["to"], r["kind"])
            self.roots.append(Event(integer(r["t"], "t", 0, self.horizon), r["id"], r["to"],
                                    r["kind"], integer(r["value"], "input")))

    def address(self, lp, kind):
        if not name_ok(lp) or lp not in self.initial or not name_ok(kind) or kind not in self.rules:
            raise ModelError(f"unknown destination or kind: {lp!r}, {kind!r}")

    def forward(self, e, before):
        rule = self.rules[e.kind]
        after = before + e.value if rule["op"] == "add" else e.value
        send = rule.get("send")
        child = None
        if send and e.time + send["delay"] <= self.horizon and (
                "at_least" not in send or after >= send["at_least"]):
            child = Event(e.time + send["delay"], e.identity + "/0", send["to"], send["kind"],
                          after if send["value"] == "state" else e.value)
        return after, child


def serial(model):
    """Global priority heap. No network, versions, history, rollback, or GVT."""
    queue = [(e.time, e.identity, e) for e in model.roots]
    heapq.heapify(queue)
    state = dict(model.initial)
    rows = []
    while queue:
        _, _, e = heapq.heappop(queue)
        before = state[e.lp]
        state[e.lp], child = model.forward(e, before)
        rows.append(e.row(before, state[e.lp]))
        if child:
            heapq.heappush(queue, (child.time, child.identity, child))
    return {"state": state, "events": rows}
