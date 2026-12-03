"""Validated finite clock networks. Z is the fixed origin."""
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
import json
from math import prod
import re


SEMANTICS = "integer-closed/observe-then-act/v1"


class Invalid(ValueError):
    pass


class Limit(Exception):
    pass


def distinct_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid(f"duplicate key: {key}")
        result[key] = value
    return result


def parse(text):
    return json.loads(text, object_pairs_hook=distinct_object)


def load(path):
    with open(path, encoding="utf-8") as stream:
        return parse(stream.read())


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names):
        raise Invalid("expected keys " + ", ".join(sorted(names)))


def integer(value, name):
    if type(value) is not int:
        raise Invalid(f"{name} must be an integer")
    return value


def name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", value):
        raise Invalid(f"invalid identifier {value!r}")
    return value


@dataclass(frozen=True)
class Link:
    event: str
    start: str
    low: int
    high: int


@dataclass(frozen=True)
class Rule:
    id: str
    start: str
    end: str
    low: int
    high: int


class Network:
    def __init__(self, raw):
        fields(raw, ("name", "horizon", "controls", "links", "rules"))
        if not isinstance(raw["name"], str) or not raw["name"].strip():
            raise Invalid("name must be nonempty text")
        self.raw = raw
        self.h = integer(raw["horizon"], "horizon")
        if not 0 <= self.h <= 32:
            raise Invalid("horizon must be 0..32")
        for key, maximum in (("controls", 7), ("links", 8), ("rules", 64)):
            if not isinstance(raw[key], list) or len(raw[key]) > maximum:
                raise Invalid(f"{key} must be a list of length <= {maximum}")
        self.controls = tuple(map(name, raw["controls"]))
        self.links = []
        for item in raw["links"]:
            fields(item, ("event", "start", "min", "max"))
            link = Link(name(item["event"]), name(item["start"]),
                        integer(item["min"], "min"), integer(item["max"], "max"))
            if not 1 <= link.low <= link.high:
                raise Invalid(f"{link.event}: require 1 <= min <= max")
            self.links.append(link)
        self.events = tuple(link.event for link in self.links)
        self.names = ("Z",) + self.controls + self.events
        if len(set(self.names)) != len(self.names):
            raise Invalid("Z, controls and observed events need unique names")
        known = {"Z", *self.controls}
        self.ordered_links = []
        while len(self.ordered_links) < len(self.links):
            layer = [link for link in self.links if link.start in known and link.event not in known]
            if not layer:
                raise Invalid("cyclic or unknown activation point")
            self.ordered_links.extend(layer)
            known.update(link.event for link in layer)
        self.rules = []
        ids = set()
        for item in raw["rules"]:
            fields(item, ("id", "from", "to", "min", "max"))
            rule = Rule(name(item["id"]), name(item["from"]), name(item["to"]),
                        integer(item["min"], "min"), integer(item["max"], "max"))
            if rule.start not in known or rule.end not in known or rule.low > rule.high or rule.id in ids:
                raise Invalid(f"{rule.id}: check endpoints, interval order and unique rule id")
            ids.add(rule.id)
            self.rules.append(rule)
        self.digest = sha256(json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def scenarios(self):
        return product(*(range(link.low, link.high + 1) for link in self.links))

    def search_slots(self):
        return (self.h + 1) ** len(self.controls) * prod(l.high - l.low + 1 for l in self.links)

    def schedule(self, durations, ticks):
        times = {"Z": 0, **dict(zip(self.controls, ticks))}
        for link in self.ordered_links:
            times[link.event] = times[link.start] + durations[link.event]
        return times

    def violations(self, times):
        errors = [f"horizon/{event}" for event, t in times.items() if t < 0 or t > self.h]
        errors.extend(r.id for r in self.rules if not r.low <= times[r.end] - times[r.start] <= r.high)
        return errors

    def tick_events(self, times, names, t):
        return tuple(sorted(k for k in names if times[k] == t))
