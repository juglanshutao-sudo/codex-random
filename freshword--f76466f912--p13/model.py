"""Reader and concrete semantics for deterministic one-register machines."""
import json
from dataclasses import dataclass


class FormatError(ValueError):
    pass


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise FormatError(f"duplicate key {key!r}")
        out[key] = value
    return out


def load(path):
    with open(path, encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=unique_object)


def name(value):
    return isinstance(value, str) and bool(value)


def names(value):
    return isinstance(value, list) and all(map(name, value)) and len(set(value)) == len(value)


@dataclass
class Machine:
    tags: tuple
    start: str
    accept: frozenset
    states: dict

    @classmethod
    def read(cls, path):
        data = load(path)
        if not isinstance(data, dict) or set(data) != {"tags", "start", "accept", "states"}:
            raise FormatError("machine needs exactly tags, start, accept, states")
        tags, states = data["tags"], data["states"]
        if not names(tags) or not tags or not isinstance(states, dict) or not all(map(name, states)):
            raise FormatError("expected nonempty tag names and named states")
        if not name(data["start"]) or data["start"] not in states:
            raise FormatError("invalid start")
        if not names(data["accept"]) or not set(data["accept"]) <= states.keys():
            raise FormatError("invalid accept list")
        for state, transitions in states.items():
            if not isinstance(transitions, dict) or transitions.keys() != set(tags):
                raise FormatError(f"{state}: transitions required for exactly the declared tags")
            for tag, guards in transitions.items():
                if not isinstance(guards, dict) or set(guards) != {"same", "other"}:
                    raise FormatError(f"{state}/{tag}: same and other branches required")
                for edge in guards.values():
                    if (not isinstance(edge, list) or len(edge) != 2 or not name(edge[0])
                            or edge[0] not in states or edge[1] not in ("keep", "store", "clear")):
                        raise FormatError(f"{state}/{tag}: invalid [target, action]")
        return cls(tuple(sorted(tags)), data["start"], frozenset(data["accept"]), states)

    def step(self, state, register, tag, datum):
        branch = "same" if register == datum else "other"
        target, action = self.states[state][tag][branch]
        after = datum if action == "store" else None if action == "clear" else register
        return target, after, branch, action


def pair(left, right):
    a, b = Machine.read(left), Machine.read(right)
    if a.tags != b.tags:
        raise FormatError("machines must declare the same tags")
    return a, b


def valid_word(value, tags):
    if not isinstance(value, list) or any(
        not isinstance(event, list) or len(event) != 2 or not name(event[0])
        or event[0] not in tags or not name(event[1]) for event in value
    ):
        raise FormatError("word must be an array of [declared tag, nonempty data name] pairs")
    return value


def run(machine, word):
    state, register = machine.start, None
    trace = []
    for tag, datum in word:
        target, after, guard, action = machine.step(state, register, tag, datum)
        trace.append({"state": state, "register": register, "tag": tag, "name": datum,
                      "guard": guard, "action": action, "target": target, "after": after})
        state, register = target, after
    return {"final": state, "accept": state in machine.accept, "trace": trace}
