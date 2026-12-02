"""Strict file formats used by both the solver and the certificate checker."""
import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path


class Invalid(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Invalid(why)


def exact_keys(obj, names, where):
    require(isinstance(obj, dict) and set(obj) == set(names.split()),
            f"{where} requires fields {names}")


def whole(value, minimum=0):
    return type(value) is int and value >= minimum


def name(value):
    return isinstance(value, str) and bool(value.strip()) and value.strip() == value


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Transition:
    id: str
    label: str | None
    pre: tuple
    post: tuple


class Net:
    def __init__(self, obj):
        exact_keys(obj, "id places transitions initial final costs", "net")
        require(name(obj["id"]), "invalid model id")
        self.id = obj["id"]
        places = obj["places"]
        require(isinstance(places, list) and places and all(map(name, places)), "invalid places")
        require(len(set(places)) == len(places), "duplicate place")
        self.places = tuple(places)
        index = {p: i for i, p in enumerate(places)}

        def vector(raw, minimum):
            require(isinstance(raw, dict), "marking/arcs must be objects")
            require(all(p in index and whole(w, minimum) for p, w in raw.items()),
                    "invalid place, multiplicity or arc weight")
            return tuple(raw.get(p, 0) for p in places)

        self.initial = vector(obj["initial"], 0)
        self.final = vector(obj["final"], 0)
        self.costs = obj["costs"]
        exact_keys(self.costs, "sync model log tau", "costs")
        require(all(whole(w) for w in self.costs.values()), "costs must be nonnegative integers")
        raw = obj["transitions"]
        require(isinstance(raw, list), "transitions must be a list")
        trans = []
        for row in raw:
            exact_keys(row, "id label pre post", "transition")
            require(name(row["id"]) and (row["label"] is None or name(row["label"])), "invalid transition")
            trans.append(Transition(row["id"], row["label"], vector(row["pre"], 1), vector(row["post"], 1)))
        require(len({t.id for t in trans}) == len(trans), "duplicate transition id")
        self.transitions = tuple(sorted(trans, key=lambda t: t.id))
        self.by_id = {t.id: t for t in self.transitions}
        self.hash = digest(obj)


def read_log(path):
    cases = {}
    empty = set()
    with open(path, encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        require(next(rows, None) == ["case", "seq", "activity"], "expected CSV header case,seq,activity")
        for row in rows:
            require(len(row) == 3 and name(row[0]), f"invalid event row ending at line {rows.line_num}")
            case, seq, label = row
            events = cases.setdefault(case, {})
            if seq == label == "":
                require(not events and case not in empty, f"duplicate or conflicting empty trace {case!r}")
                empty.add(case)
                continue
            require(case not in empty and seq.isascii() and seq.isdecimal() and int(seq) > 0 and name(label),
                    f"invalid seq/activity at line {rows.line_num}")
            n = int(seq)
            require(n not in events, f"duplicate event sequence {case!r}/{n}")
            events[n] = label
    require(cases, "CSV contains no cases")
    return {case: sorted(events.items()) for case, events in cases.items()}
