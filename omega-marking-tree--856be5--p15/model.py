"""Strict, shared decoder for ordinary weighted place/transition models."""
import hashlib
import json
from pathlib import Path

OMEGA = "ω"


class Invalid(ValueError):
    pass


def read_json(path):
    def unique(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise Invalid(f"{path}: duplicate JSON member {k!r}")
            out[k] = v
        return out

    return json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=unique)


def fields(obj, expected, location):
    if type(obj) is not dict:
        raise Invalid(f"{location}: expected object")
    extra, missing = set(obj) - set(expected), set(expected) - set(obj)
    if extra or missing:
        raise Invalid(f"{location}: unsupported {sorted(extra)} / missing {sorted(missing)} keys")


def natural_vector(v, n, where):
    if type(v) is not list or len(v) != n or any(type(x) is not int or x < 0 for x in v):
        raise Invalid(f"{where}: expected {n} nonnegative integers")


def name(s):
    return isinstance(s, str) and bool(s.strip()) and s.isprintable()


def validate(net):
    fields(net, ["places", "initial", "transitions", "targets"], "model")
    places = net["places"]
    if type(places) is not list or not places or not all(map(name, places)) or len(set(places)) != len(places):
        raise Invalid("places: expected unique nonempty printable names")
    n = len(places)
    natural_vector(net["initial"], n, "initial")
    if type(net["transitions"]) is not list or type(net["targets"]) is not list:
        raise Invalid("transitions and targets must be arrays")
    names = set()
    for i, transition in enumerate(net["transitions"]):
        where = f"transitions[{i}]"
        fields(transition, ["name", "pre", "post"], where)
        t = transition["name"]
        if not name(t) or t in names:
            raise Invalid(f"{where}: duplicate or invalid transition name")
        names.add(t)
        for arc in ("pre", "post"):
            natural_vector(transition[arc], n, f"{where}.{arc}")
    for i, target in enumerate(net["targets"]):
        natural_vector(target, n, f"targets[{i}]")


def with_targets(net, targets):
    queried = dict(net, targets=targets)
    validate(queried)
    return queried


def digest(net):
    data = json.dumps(net, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf8")).hexdigest()
