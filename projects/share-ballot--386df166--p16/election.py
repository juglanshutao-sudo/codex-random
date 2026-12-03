"""Input boundary shared by solver and checker. Numeric inputs remain exact."""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
import re


def unique(pairs):
    obj = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError(f"repeated key {key!r}")
        obj[key] = val
    return obj


def load(path):
    with open(path, encoding="utf-8") as src:
        return json.load(src, object_pairs_hook=unique)


def amount(val):
    if type(val) is int and val >= 0:
        return Fraction(val)
    if type(val) is str and re.fullmatch(r"[0-9]+(?:/[1-9][0-9]*|\.[0-9]+)?", val):
        return Fraction(val)
    raise ValueError(f"expected an exact nonnegative amount, got {val!r}")


def named_map(obj, field):
    if type(obj) is not dict:
        raise ValueError(f"{field} must be an object")
    if any(not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", key) for key in obj):
        raise ValueError(f"{field} IDs must be 1–128 ASCII letters, digits, _ or -")
    return sorted(obj)


@dataclass
class Election:
    budget: Fraction
    costs: dict
    voters: list
    supporters: dict
    fingerprint: str


def read_election(data):
    if type(data) is not dict or set(data) != {"budget", "projects", "ballots"}:
        raise ValueError("an election needs budget, projects and ballots")
    budget = amount(data["budget"])
    projects = named_map(data["projects"], "projects")
    costs = {p: amount(data["projects"][p]) for p in projects}
    if any(c <= 0 for c in costs.values()):
        raise ValueError("project costs must be positive")
    voters = named_map(data["ballots"], "ballots")
    if not voters:
        raise ValueError("at least one voter is required")
    supporters = {p: [] for p in projects}
    for voter in voters:
        ballot = data["ballots"][voter]
        if type(ballot) is not list or any(type(p) is not str or p not in costs for p in ballot):
            raise ValueError(f"invalid approval list for {voter}")
        if len(set(ballot)) != len(ballot):
            raise ValueError(f"duplicate approval by {voter}")
        for project in ballot:
            supporters[project].append(voter)
    canonical = [str(budget), [(p, str(costs[p])) for p in projects], voters, supporters]
    digest = sha256(json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return Election(budget, costs, voters, supporters, digest)
