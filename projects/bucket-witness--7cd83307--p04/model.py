"""Exact and incremental matching of two-table, one-slot cuckoo instances."""
from collections import defaultdict, deque
import hashlib
import random


def integer(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}")
    return value


def instance(data):
    if not isinstance(data, dict):
        raise ValueError("expected an object with width and pairs")
    width = integer(data.get("width"), "width", 1)
    if not isinstance(data.get("pairs"), list):
        raise ValueError("pairs must be an array of [left, right] local indices")
    pairs = []
    for key, pair in enumerate(data["pairs"]):
        if (not isinstance(pair, list) or len(pair) != 2 or
                any(type(slot) is not int or not 0 <= slot < width for slot in pair)):
            raise ValueError(f"pairs[{key}] must contain two integers from 0 through {width - 1}")
        pairs.append((pair[0], width + pair[1]))
    return width, pairs


def derived_seed(seed, trial, stream):
    material = f"bucket-witness-v1/{seed}/{trial}/{stream}".encode("ascii")
    return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")


def verified_layout(pairs, layout, complete=False):
    if not isinstance(layout, list) or any(s is not None and type(s) is not int for s in layout):
        return False
    slots = [slot for slot in layout if slot is not None]
    return (len(layout) == len(pairs) and len(slots) == len(set(slots)) and
            (not complete or len(slots) == len(pairs)) and
            all(slot is None or slot in pair for slot, pair in zip(layout, pairs)))


def matching(pairs):
    """Maximum key-to-bucket matching, specialized to degree-two keys.

    Pick a spanning tree per connected component. Root it at an endpoint of a
    surplus edge, when available. Match every tree edge to its child and one
    surplus edge to the root. This saturates min(edge count, vertex count).
    """
    parent = {}
    trees = defaultdict(list)
    surplus = []

    def root(slot):
        parent.setdefault(slot, slot)
        while parent[slot] != slot:
            parent[slot] = parent[parent[slot]]
            slot = parent[slot]
        return slot

    for key, (left, right) in enumerate(pairs):
        a, b = root(left), root(right)
        if a == b:
            surplus.append(key)
        else:
            parent[b] = a
            trees[left].append((right, key))
            trees[right].append((left, key))

    vertices = defaultdict(list)
    edges = defaultdict(list)
    extra = defaultdict(list)
    for slot in parent:
        vertices[root(slot)].append(slot)
    for key, (left, _) in enumerate(pairs):
        edges[root(left)].append(key)
    for key in surplus:
        extra[root(pairs[key][0])].append(key)

    layout = [None] * len(pairs)
    obstacles = []
    for component, slots in vertices.items():
        spare = extra[component]
        start = pairs[spare[0]][0] if spare else slots[0]
        if spare:
            layout[spare[0]] = start
        visit = [(start, None)]
        while visit:
            current, previous = visit.pop()
            for other, key in trees[current]:
                if other != previous:
                    layout[key] = other
                    visit.append((other, current))
        if len(spare) > 1:
            obstacles.append({"keys": edges[component], "slots": sorted(slots),
                              "deficit": len(spare) - 1})
    missing = sum(c["deficit"] for c in obstacles)
    return {"feasible": missing == 0, "maximum_placed": len(pairs) - missing,
            "layout": layout, "hall_obstructions": obstacles}


def verify_matching(pairs, result):
    """Validate a constructive lower bound and disjoint Hall upper bounds."""
    if (not isinstance(result, dict) or type(result.get("feasible")) is not bool or
            type(result.get("maximum_placed")) is not int or
            not isinstance(result.get("hall_obstructions"), list)):
        return False
    layout = result.get("layout")
    if not verified_layout(pairs, layout):
        return False
    used_keys, used_slots = set(), set()
    missing = 0
    for obs in result["hall_obstructions"]:
        if (not isinstance(obs, dict) or type(obs.get("deficit")) is not int or
                any(not isinstance(obs.get(field), list) or
                    any(type(item) is not int for item in obs[field]) for field in ("keys", "slots"))):
            return False
        keys, slots = set(obs["keys"]), set(obs["slots"])
        if (not keys or len(keys) != len(obs["keys"]) or len(slots) != len(obs["slots"]) or
                any(type(k) is not int or not 0 <= k < len(pairs) for k in keys) or
                slots != {s for k in keys for s in pairs[k]} or
                keys & used_keys or slots & used_slots or
                len(keys) - len(slots) != obs["deficit"] or obs["deficit"] <= 0):
            return False
        used_keys.update(keys)
        used_slots.update(slots)
        missing += obs["deficit"]
    placed = len(layout) - layout.count(None)
    return (placed == result["maximum_placed"] == len(pairs) - missing and
            result["feasible"] == (missing == 0))


def alternate(pair, slot):
    return pair[1] if pair[0] == slot else pair[0]


def online_result(table, size, failed_key, probes, moves):
    layout = [None] * size
    for slot, key in table.items():
        layout[key] = slot
    return {"completed": failed_key is None, "first_failed_key": failed_key,
            "layout": layout, "probes": probes, "committed_evictions": moves}


def kick_walk(pairs, budget, sides, trace=False):
    """Probe both candidate slots, then evict at most budget residents per key."""
    table = {}
    probes = moves = 0
    for key, pair in enumerate(pairs):
        for slot in pair:
            probes += 1
            if slot not in table:
                table[slot] = key
                break
        else:
            active, slot = key, pair[sides[key]]
            undo = []
            while slot in table and len(undo) < budget:
                displaced = table[slot]
                undo.append((slot, active, displaced))
                table[slot] = active
                active, slot = displaced, alternate(pairs[displaced], slot)
                probes += 1
            if slot in table:
                for previous, _, old in reversed(undo):
                    table[previous] = old
                result = online_result(table, len(pairs), key, probes, moves)
                result["failed_attempt"] = {"tentative_evictions": len(undo),
                                            "blocked_key": active, "blocked_slot": slot}
                if trace:
                    result["failed_attempt"]["steps"] = [
                        {"slot": s, "incoming": k, "displaced": old} for s, k, old in undo]
                return result
            table[slot] = active
            moves += len(undo)
    return online_result(table, len(pairs), None, probes, moves)


def augment(pairs, max_evictions=None):
    """Online shortest relocation path, optionally capped in moved residents."""
    table = {}
    probes = moves = max_depth = 0
    for key, pair in enumerate(pairs):
        previous = {s: None for s in pair}
        queue = deque((slot, 0) for slot in pair)
        while queue:
            slot, search_depth = queue.popleft()
            probes += 1
            if slot not in table:
                break
            if max_evictions is not None and search_depth >= max_evictions:
                continue
            nxt = alternate(pairs[table[slot]], slot)
            if nxt not in previous:
                previous[nxt] = slot
                queue.append((nxt, search_depth + 1))
        else:
            result = online_result(table, len(pairs), key, probes, moves)
            result["max_depth"] = max_depth
            return result
        depth = 0
        while previous[slot] is not None:
            predecessor = previous[slot]
            table[slot] = table[predecessor]
            slot = predecessor
            depth += 1
        table[slot] = key
        moves += depth
        max_depth = max(max_depth, depth)
    result = online_result(table, len(pairs), None, probes, moves)
    result["max_depth"] = max_depth
    return result


def check_online(pairs, online):
    failed = online["first_failed_key"]
    completed = len(pairs) if failed is None else failed
    layout = online["layout"]
    return (verified_layout(pairs, layout) and online["completed"] == (failed is None) and
            all(s is not None for s in layout[:completed]) and
            all(s is None for s in layout[completed:]))


def inspect(width, pairs, seed, budget):
    sides = random.Random(seed).choices((0, 1), k=len(pairs))
    exact = matching(pairs)
    bfs = augment(pairs)
    bounded = augment(pairs, max_evictions=budget)
    walk = kick_walk(pairs, budget, sides, trace=True)
    if (not verify_matching(pairs, exact) or not check_online(pairs, walk) or
            not check_online(pairs, bfs) or not check_online(pairs, bounded) or
            bounded["max_depth"] > budget or bfs["completed"] != exact["feasible"]):
        raise RuntimeError("matching or online placement validation failed")
    fail = walk["first_failed_key"]
    prefix = None
    if fail is not None:
        prefix = matching(pairs[:fail + 1])
        if not verify_matching(pairs[:fail + 1], prefix):
            raise RuntimeError("prefix certificate validation failed")
    cause = ("completed" if fail is None else
             "budget_exhausted_on_feasible_prefix" if prefix["feasible"] else
             "structurally_impossible_prefix")
    return {"width": width, "keys": len(pairs), "kick_budget": budget, "walk_seed": seed,
            "decision": cause, "full_graph": exact, "walk": walk, "augment": bfs,
            "bounded_augment": bounded,
            "failed_prefix_oracle": prefix}
