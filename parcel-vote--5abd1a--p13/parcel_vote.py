#!/usr/bin/env python3
"""ParcelVote. Single-winner IRV with exact weights and verifiable tie branches."""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

RULE = "parcelvote.irv.strict-active.parallel-ties.v1"
MAX_STATES = 16384
MAX_CANDIDATES = 32
MAX_ROWS = 20000
MAX_PROFILE_BYTES = 8 * 1024 * 1024

class Invalid(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise Invalid(message)

def read_json(raw):
    def unique(pairs):
        data = {}
        for key, value in pairs:
            require(key not in data, f"duplicate field: {key}")
            data[key] = value
        return data
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)

def name_ok(name):
    return (type(name) is str and 0 < len(name) <= 64 and name.isprintable()
            and name == name.strip())

@dataclass(frozen=True)
class Profile:
    names: tuple
    rows: tuple
    scale: int
    digest: str

    @property
    def root(self):
        return (1 << len(self.names)) - 1

    def members(self, mask):
        return [i for i in range(len(self.names)) if mask & (1 << i)]

def load_profile(path):
    with path.open("rb") as handle:
        return parse(handle.read(MAX_PROFILE_BYTES + 1))

def parse(raw):
    require(len(raw) <= MAX_PROFILE_BYTES, "profile exceeds 8 MiB")
    data = read_json(raw)
    require(type(data) is dict and set(data) == {"candidates", "ballots"}, "expected candidates and ballots")
    names = data["candidates"]
    require(type(names) is list and 1 <= len(names) <= MAX_CANDIDATES and all(map(name_ok, names)), "invalid candidate list")
    require(len(names) == len(set(names)), "candidate names must be distinct")
    indexes = {c: i for i, c in enumerate(names)}
    groups = Counter()
    ballots = data["ballots"]
    require(type(ballots) is list and len(ballots) <= MAX_ROWS, "invalid ballot list or too many rows")
    scale = 1
    for n, row in enumerate(ballots, 1):
        require(type(row) is dict and set(row) == {"weight", "rank"}, f"ballot {n}: expected weight and rank")
        rank, value = row["rank"], row["weight"]
        require(type(rank) is list and len(rank) <= len(names)
                and all(type(c) is str and c in indexes for c in rank)
                and len(rank) == len(set(rank)), f"ballot {n}: unknown, repeated or invalid candidate")
        require(type(value) in (int, str) and re.fullmatch(r"[1-9][0-9]{0,17}(/[1-9][0-9]{0,17})?", str(value)),
                f"ballot {n}: expected positive integer or p/q, at most 18 digits per component")
        weight = Fraction(value)
        scale = math.lcm(scale, weight.denominator)
        require(scale.bit_length() <= 512, "common denominator exceeds 512 bits")
        groups[tuple(indexes[c] for c in rank)] += weight
    return Profile(tuple(names), tuple(groups.items()), scale, hashlib.sha256(raw).hexdigest())

def state_id(mask):
    return format(mask, "x")

def encode_flows(profile, amounts):
    return [{"to": (profile.names[c] if c >= 0 else None), "weight": str(w)}
            for c, w in sorted(amounts.items()) if w]

def summarize(profile, nodes, boundary):
    confirmed = {node["winner"] for node in nodes.values() if node["winner"] is not None}
    upper = confirmed | {profile.names[i] for mask in boundary for i in profile.members(mask)}
    return {"complete": not boundary, "confirmed": sorted(confirmed), "possible_upper": sorted(upper),
            "no_active_terminal": any(n["active_weight"] == "0" for n in nodes.values())}

def count(profile, limit):
    require(type(limit) is int and 1 <= limit <= MAX_STATES, f"state limit must be 1..{MAX_STATES}")
    rows = [(rank, int(weight * profile.scale)) for rank, weight in profile.rows]
    total = sum(w for _, w in rows)
    nodes, boundary = {}, set()
    stack = [profile.root]
    while stack:
        mask = stack.pop()
        key = state_id(mask)
        if key in nodes or mask in boundary:
            continue
        if len(nodes) == limit:
            boundary.add(mask)
            continue
        members = profile.members(mask)
        tally = {i: 0 for i in members}
        parcels = defaultdict(Counter)
        for ranking, ticks in rows:
            available = (i for i in ranking if i in tally)
            first = next(available, -1)
            if first != -1:
                tally[first] += ticks
                parcels[first][next(available, -1)] += ticks
        active = sum(tally.values())
        winner = next((i for i in members if 2*tally[i] > active), None)
        def fraction(ticks):
            return Fraction(ticks, profile.scale)
        edges = []
        pending = []
        if active and winner is None:
            low = min(tally.values())
            for i in members:
                if tally[i] == low:
                    child = mask ^ (1 << i)
                    flows = {dest: fraction(w) for dest, w in parcels[i].items()}
                    edges.append({"drop": profile.names[i], "child": state_id(child),
                                  "transfers": encode_flows(profile, flows)})
                    pending.append(child)
        nodes[key] = {"counts": {profile.names[i]: str(fraction(tally[i])) for i in members},
                      "active_weight": str(fraction(active)), "exhausted": str(fraction(total-active)),
                      "winner": profile.names[winner] if winner is not None else None, "edges": edges}
        stack.extend(reversed(pending))
    return {"rule": RULE, "input_sha256": profile.digest, "state_limit": limit,
            "total": str(Fraction(total, profile.scale)), "root": state_id(profile.root),
            "nodes": nodes, "frontier": sorted(state_id(m) for m in boundary),
            **summarize(profile, nodes, boundary)}

def verify(profile, cert):
    """Replay each reachable node from original fractions and recompute each losing parcel."""
    require(type(cert) is dict and cert.get("rule") == RULE, "unknown certificate rule")
    require(cert.get("input_sha256") == profile.digest, "input SHA-256 mismatch")
    limit = cert.get("state_limit")
    require(type(limit) is int and 1 <= limit <= MAX_STATES, "invalid state limit")
    total = sum((w for _, w in profile.rows), Fraction())
    require(cert.get("total") == str(total) and cert.get("root") == state_id(profile.root), "wrong total or root")
    nodes = cert.get("nodes")
    require(type(nodes) is dict and 1 <= len(nodes) <= limit, "invalid node count")
    checked, boundary = set(), set()
    stack = [profile.root]
    while stack:
        mask = stack.pop()
        key = state_id(mask)
        if key in checked:
            continue
        if key not in nodes:
            boundary.add(mask)
            continue
        checked.add(key)
        node = nodes[key]
        require(type(node) is dict, f"invalid node {key}")
        members = profile.members(mask)
        tallies = {i: Fraction() for i in members}
        donations = defaultdict(list)
        for ranking, weight in profile.rows:
            live = [i for i in ranking if i in tallies]
            if live:
                tallies[live[0]] += weight
                donations[live[0]].append((live[1:], weight))
        active = sum(tallies.values())
        expected = {profile.names[i]: str(tallies[i]) for i in members}
        require(node.get("counts") == expected and node.get("exhausted") == str(total-active)
                and node.get("active_weight") == str(active), f"tally mismatch at {key}")
        majority = [profile.names[i] for i in members if tallies[i] > Fraction(active, 2)]
        require("winner" in node and node["winner"] == next(iter(majority), None), f"winner mismatch at {key}")
        eligible = [i for i in members if active and not majority and tallies[i] == min(tallies.values())]
        edges = node.get("edges")
        require(type(edges) is list and len(edges) == len(eligible), f"missing or extra edges at {key}")
        for edge, loser in zip(edges, eligible):
            child = mask ^ (1 << loser)
            amounts = Counter()
            for rest, weight in donations[loser]:
                amounts[rest[0] if rest else -1] += weight
            require(edge == {"drop": profile.names[loser], "child": state_id(child),
                             "transfers": encode_flows(profile, amounts)}, f"illegal transfer or elimination at {key}")
            stack.append(child)
    require(checked == set(nodes), "disconnected nodes")
    require(not boundary or len(nodes) == limit, "unused budget on partial audit")
    require(cert.get("frontier") == sorted(state_id(m) for m in boundary), "wrong frontier")
    for field, value in summarize(profile, nodes, boundary).items():
        require(type(cert.get(field)) is type(value) and cert[field] == value, f"wrong {field}")
    return len(checked)

def verified_summary(cert):
    n = len(cert["nodes"])
    state = "complete" if cert["complete"] else "partial"
    lines = [f"Verified {n} states. Search {state}."]
    if cert["no_active_terminal"]:
        lines.append(f"No winner: all {cert['total']} ballot weight exhausted.")
    else:
        lines.append(f"Confirmed winners {json.dumps(cert['confirmed'], ensure_ascii=False)}.")
    if not cert["complete"]:
        unresolved = sorted(set(cert["possible_upper"]) - set(cert["confirmed"]))
        lines.append(f"{len(cert['frontier'])} unexpanded state(s). Additional candidates still possible "
                     f"{json.dumps(unresolved, ensure_ascii=False)}. Increase --max-states to explore remaining transfers.")
    return "\n".join(lines)

def explain(cert):
    """Count elimination histories in the DAG and retain one witness per attainable winner."""
    nodes, root = cert["nodes"], cert["root"]
    paths = Counter({root: 1})
    parent = {}
    first_win = {}
    completed = Counter()
    depth_order = sorted(nodes, key=lambda key: -int(key, 16).bit_count())
    for key in depth_order:
        node = nodes[key]
        if not node["edges"]:
            completed[node["winner"]] += paths[key]
            first_win.setdefault(node["winner"], key)
        for edge in node["edges"]:
            child = edge["child"]
            paths[child] += paths[key]
            parent.setdefault(child, (key, edge))
    lines = [verified_summary(cert), f"Completed elimination histories: {sum(completed.values())}."]
    if cert["frontier"]:
        unfinished = sum(paths[key] for key in cert["frontier"])
        lines.append(f"Unfinished elimination prefixes: {unfinished}.")
    for winner, target in first_win.items():
        outcome = f"Winner {winner}" if winner is not None else "No active vote"
        lines.append(f"\n{outcome} | {completed[winner]} completed history/histories")
        path = []
        key = target
        while key != root:
            key, edge = parent[key]
            path.append((key, edge))
        for n, (key, edge) in enumerate(reversed(path), 1):
            node = nodes[key]
            eliminated = edge["drop"]
            merged = ", ".join(f"{item['weight']} to {json.dumps(item['to'], ensure_ascii=False) if item['to'] is not None else 'exhausted'}"
                               for item in edge["transfers"]) or "no weight"
            choices = [e["drop"] for e in node["edges"]]
            lines.append(f"  Round {n} | active {node['active_weight']}, exhausted {node['exhausted']}, "
                         f"lowest {json.dumps(choices, ensure_ascii=False)} at {node['counts'][eliminated]}. "
                         f"Drop {json.dumps(eliminated, ensure_ascii=False)}; {merged}.")
        end = nodes[target]
        lines.append(f"  Final | active {end['active_weight']}, exhausted {end['exhausted']}, "
                     f"counts {json.dumps(end['counts'], ensure_ascii=False)}.")
    return "\n".join(lines)

def save(path, data, protected=()):
    if path is None:
        print(data, end="")
        return
    path = Path(path)
    require(not any(path.resolve() == p.resolve() or (path.exists() and path.samefile(p)) for p in protected),
            "output must differ from input")
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as f:
        tmp = f.name
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            os.unlink(tmp)
            raise
    try:
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    counting = sub.add_parser("count", help="emit a JSON transfer certificate")
    counting.add_argument("profile", type=Path)
    counting.add_argument("--max-states", type=int, default=4096)
    counting.add_argument("-o", "--output", type=Path)
    verifying = sub.add_parser("verify", help="recalculate transfers against the original ballot file")
    verifying.add_argument("profile", type=Path)
    verifying.add_argument("certificate", type=Path)
    explanation = sub.add_parser("explain", help="verify and show one transfer history per confirmed winner")
    explanation.add_argument("profile", type=Path)
    explanation.add_argument("certificate", type=Path)
    args = parser.parse_args(argv)
    try:
        profile = load_profile(args.profile)
        if args.command == "count":
            cert = count(profile, args.max_states)
            save(args.output, json.dumps(cert, ensure_ascii=False, indent=2) + "\n", [args.profile])
            if not cert["complete"]:
                print("PARTIAL search; confirmed winners form a lower bound. See frontier and possible_upper.", file=sys.stderr)
            return 0 if cert["complete"] else 3
        cert = read_json(args.certificate.read_bytes())
        verify(profile, cert)
        print(explain(cert) if args.command == "explain" else verified_summary(cert))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ParcelVote: {exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
