"""Read a complete, finite deterministic transition table."""
from dataclasses import dataclass
import json
from pathlib import Path


def unique_keys(entries):
    mapping = {}
    for key, value in entries:
        if key in mapping:
            raise ValueError(f"duplicate JSON key {key!r}")
        mapping[key] = value
    return mapping


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)


def names(items, field):
    if not isinstance(items, list) or any(not isinstance(x, str) or not x.strip() for x in items):
        raise ValueError(f"{field} must be a list of nonblank string labels")
    for x in items:
        x.encode("utf-8")
    if len(set(items)) != len(items):
        raise ValueError(f"duplicate label in {field}")
    return tuple(items)


def exact_keys(mapping, expected, section):
    if not isinstance(mapping, dict):
        raise ValueError(f"{section} must be a JSON object")
    if set(mapping) != set(expected):
        missing = sorted(set(expected) - set(mapping))
        extra = sorted(set(mapping) - set(expected))
        raise ValueError(f"{section} missing {missing}, unexpected {extra}")


@dataclass
class Machine:
    states: tuple
    alphabet: tuple
    transitions: dict

    @classmethod
    def parse(cls, obj):
        exact_keys(obj, ("states", "alphabet", "transitions"), "DFA")
        states = names(obj["states"], "states")
        if not states:
            raise ValueError("states must contain at least one label")
        alphabet = names(obj["alphabet"], "alphabet")
        transitions = obj["transitions"]
        exact_keys(transitions, states, "transitions")
        state_set = set(states)
        for state in states:
            row = transitions[state]
            exact_keys(row, alphabet, f"transitions[{state!r}]")
            for letter, target in row.items():
                if not isinstance(target, str) or target not in state_set:
                    raise ValueError(f"unknown target {target!r} from {state!r} with {letter!r}")
        return cls(states, alphabet, transitions)
