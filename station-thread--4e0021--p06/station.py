"""Audit GTFS station pathways under a declared lift-closure scenario."""

import argparse
from collections import defaultdict
import csv
import hashlib
import heapq
import io
from itertools import combinations
import json
import math
from pathlib import Path
import zipfile

MODES = {
    "1": "walkway",
    "2": "stairs",
    "3": "moving sidewalk",
    "4": "escalator",
    "5": "elevator",
    "6": "fare gate",
    "7": "exit gate",
}


def tables(source):
    names = ("stops.txt", "pathways.txt", "levels.txt")
    if source.is_dir():
        return {
            name: (source / name).read_bytes()
            for name in names
            if (source / name).exists()
        }
    with zipfile.ZipFile(source) as z:
        for name in names:
            if z.namelist().count(name) > 1:
                raise ValueError(f"duplicate ZIP entry {name}")
        return {name: z.read(name) for name in names if name in z.namelist()}


def records(files, name, key, columns):
    if name not in files:
        return {}
    reader = csv.DictReader(
        io.StringIO(files[name].decode("utf-8-sig"), newline=""), strict=True
    )
    headers = reader.fieldnames or []
    missing = sorted({key, *columns} - set(headers))
    if missing or len(headers) != len(set(headers)):
        raise ValueError(f"{name}: missing columns {missing} or duplicate header")
    rows = {}
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(
                f"{name} row ending on line {reader.line_num}: incorrect column count"
            )
        if not row[key] or row[key] in rows:
            raise ValueError(
                f"{name} line {reader.line_num}: empty or duplicate {key} {row[key]!r}"
            )
        rows[row[key]] = row
    return rows


def number(value, field, identifier, *, integer=False):
    if value in (None, ""):
        return None
    try:
        result = int(value) if integer else float(value)
        if not math.isfinite(result):
            raise ValueError
        return result
    except ValueError:
        raise ValueError(f"{identifier}: invalid {field} {value!r}") from None


def load(source, station):
    files = tables(source)
    if "stops.txt" not in files:
        raise ValueError("stops.txt missing from feed root")
    stops = records(files, "stops.txt", "stop_id", ["parent_station", "location_type"])
    for identifier, stop in stops.items():
        access = stop.get("stop_access") or ""
        if access and (access not in ("0", "1") or
                       stop["location_type"] not in ("", "0") or not stop["parent_station"]):
            raise ValueError(f"{identifier}: invalid stop_access {access!r} for this stop")
    paths = records(
        files,
        "pathways.txt",
        "pathway_id",
        ["from_stop_id", "to_stop_id", "pathway_mode", "is_bidirectional"],
    )
    levels = records(files, "levels.txt", "level_id", ["level_index"])
    if station not in stops or stops[station]["location_type"] != "1":
        raise ValueError(f"{station!r} is not a station (location_type 1)")
    if stops[station]["parent_station"]:
        raise ValueError(f"{station}: a station must not have a parent")
    children = {i for i, s in stops.items() if s["parent_station"] == station}
    platforms = {i for i in children if stops[i]["location_type"] in ("", "0")}
    areas = {
        i
        for i, s in stops.items()
        if s["parent_station"] in platforms and s["location_type"] == "4"
    }
    for i in children:
        if stops[i]["location_type"] not in ("", "0", "2", "3"):
            raise ValueError(
                f'{i}: invalid direct station child of type {stops[i]["location_type"]!r}'
            )
    core = children | areas
    shared = set()
    boundary = []
    for name, row in paths.items():
        a, b = row["from_stop_id"], row["to_stop_id"]
        if (a in core) != (b in core):
            outside = b if a in core else a
            if outside not in stops or outside == station:
                raise ValueError(f"{name}: invalid endpoint {outside!r}")
            if stops[outside]["location_type"] == "2":
                external_parent = stops.get(stops[outside]["parent_station"], {})
                if external_parent.get("location_type") != "1":
                    raise ValueError(
                        f"{outside}: shared entrance lacks a valid parent station"
                    )
                shared.add(outside)
            else:
                boundary.append(name)
    nodes = {}
    for i in sorted(core | shared):
        s = stops[i]
        parent = s["parent_station"]
        level = s.get("level_id", "")
        if level and level not in levels:
            raise ValueError(f"{i}: unknown level {level!r}")
        value = s.get("wheelchair_boarding") or "0"
        inherited = i
        if value == "0" and s["location_type"] in ("2", "", "0", "4"):
            while parent in stops:
                inherited = parent
                parent_row = stops[parent]
                value = parent_row.get("wheelchair_boarding") or "0"
                if value != "0" or parent_row["location_type"] == "1":
                    break
                parent = parent_row["parent_station"]
        if value not in ("0", "1", "2"):
            raise ValueError(f"{i}: invalid wheelchair_boarding {value!r}")
        nodes[i] = dict(
            name=s.get("stop_name", ""),
            type=s["location_type"] or "0",
            parent=s["parent_station"],
            level=level,
            wheelchair=value,
            wheelchair_source=inherited,
            street_access={"0": False, "1": True}.get(s.get("stop_access")),
        )
    area_parents = {nodes[i]["parent"] for i in areas}
    targets = sorted(platforms - area_parents | areas)
    entrances = sorted(i for i, s in nodes.items() if s["type"] == "2")
    edges = {}
    adj = defaultdict(list)
    incident = set()
    for key, r in sorted(paths.items()):
        a, b = r["from_stop_id"], r["to_stop_id"]
        if a not in nodes or b not in nodes or not ({a, b} & core):
            continue
        mode, direction = r["pathway_mode"], r["is_bidirectional"]
        if (
            mode not in MODES
            or direction not in ("0", "1")
            or (mode == "7" and direction == "1")
        ):
            raise ValueError(
                f"{key}: invalid pathway mode or direction: {mode}/{direction}"
            )
        if (
            {a, b} & area_parents
            or nodes[a]["street_access"]
            or nodes[b]["street_access"]
        ):
            raise ValueError(
                f"{key}: forbidden endpoint (platform with boarding areas or direct street access)"
            )
        seconds = number(r.get("traversal_time"), "traversal_time", key, integer=True)
        width = number(r.get("min_width"), "min_width", key)
        stairs = number(r.get("stair_count"), "stair_count", key, integer=True)
        if (
            (seconds is not None and seconds <= 0)
            or (width is not None and width <= 0)
            or stairs == 0
        ):
            raise ValueError(f"{key}: nonpositive width/time or zero stair count")
        edges[key] = dict(
            start=a,
            end=b,
            mode=MODES[mode],
            bidirectional=direction == "1",
            facility=r.get("facility_id", ""),
            seconds=seconds,
            width_m=width,
            slope=number(r.get("max_slope"), "max_slope", key),
            stairs=stairs,
            sign=r.get("signposted_as", ""),
            reverse_sign=r.get("reversed_signposted_as", ""),
        )
        adj[a].append((key, b, False))
        incident.update([a, b])
        if direction == "1":
            adj[b].append((key, a, True))
    inventory = dict(
        station=station,
        station_name=stops[station].get("stop_name", ""),
        entrances=entrances,
        targets=targets,
        nodes=nodes,
        edges=edges,
        levels={
            i: levels[i] for i in sorted({s["level"] for s in nodes.values()} - {""})
        },
        shared_entrances=sorted(shared),
        excluded_boundary_paths=sorted(boundary),
        unsurveyed=sorted((core | shared) - area_parents - incident),
        pathways_file_present="pathways.txt" in files,
        source_sha256={
            k: hashlib.sha256(v).hexdigest() for k, v in sorted(files.items())
        },
    )
    return inventory, adj


def conditions(e, node_a, node_b, policy):
    blocked, conditional = [], []
    if e["mode"] in ("stairs", "escalator") or e["stairs"]:
        blocked.append("steps_or_escalator")
    if e["mode"] == "moving sidewalk":
        if not policy["allow_moving"]:
            blocked.append("moving_sidewalk_excluded")
        else:
            conditional.append("moving_sidewalk_assumed_usable")
    if abs(e["slope"] or 0) > policy["max_slope"]:
        blocked.append("excess_slope")
    if e["width_m"] is None:
        conditional.append("width_unreported")
    elif e["width_m"] < policy["min_width_m"]:
        blocked.append("insufficient_width")
    for node in (node_a, node_b):
        if node["type"] in ("0", "2", "4"):
            if node["wheelchair"] == "2":
                blocked.append("stop_declares_inaccessible")
            elif node["wheelchair"] == "0":
                conditional.append("stop_accessibility_unspecified")
    return sorted(set(blocked)), sorted(set(conditional))


def search(inv, adj, start, closed, restricted, policy):
    # The rank favors complete evidence first, then the fewest uncertain edges,
    # then fewest hops. Stable edge order and the heap settle ties by stop ID.
    best = {start: (0, 0)}
    previous = {}
    rejected = defaultdict(dict)
    heap = [(0, 0, start)]
    while heap:
        unknown, hops, node = heapq.heappop(heap)
        if best[node] != (unknown, hops):
            continue
        for key, end, reverse in adj[node]:
            e = inv["edges"][key]
            blocked, cautions = [], []
            if restricted:
                blocked, cautions = conditions(
                    e, inv["nodes"][node], inv["nodes"][end], policy
                )
            if key in closed:
                blocked.append("closed")
            if blocked:
                rejected[node][(key, end)] = blocked
                continue
            rank = (unknown + bool(cautions), hops + 1)
            if end in best and best[end] <= rank:
                continue
            best[end] = rank
            previous[end] = (node, key, reverse, cautions)
            heapq.heappush(heap, (*rank, end))
    return best, previous, rejected


def outcome(inv, start, goal, state):
    best, previous, rejected = state
    if goal not in best:
        uncertain = []
        if not inv["edges"]:
            uncertain.append("station_pathways_missing")
        if start in inv["unsurveyed"] or goal in inv["unsurveyed"]:
            uncertain.append("endpoint_without_pathways")
        if inv["excluded_boundary_paths"]:
            uncertain.append("station_boundary_excludes_through_routes")
        if inv["nodes"][start]["street_access"] or inv["nodes"][goal]["street_access"]:
            uncertain.append("direct_street_access_outside_station_graph")
        frontier = [
            dict(pathway=k, start=n, end=v, reasons=why)
            for n in sorted(best)
            for (k, v), why in sorted(rejected[n].items())
            if v not in best
        ]
        incoming = [
            k
            for k, e in inv["edges"].items()
            if not e["bidirectional"] and e["end"] in best and e["start"] not in best
        ]
        return dict(
            status="unknown" if uncertain else "no_route",
            reasons=uncertain,
            reached=sorted(best),
            blocked_frontier=frontier,
            incoming_only=incoming,
        )
    steps = []
    known = 0
    missing = 0
    current = goal
    while current != start:
        node, key, reverse, cautions = previous[current]
        e = inv["edges"][key]
        missing += e["seconds"] is None
        known += e["seconds"] or 0
        steps.append(
            dict(
                pathway=key,
                start=node,
                end=current,
                reverse=reverse,
                conditions=cautions,
            )
        )
        current = node
    return dict(
        status="conditional" if best[goal][0] else "modeled",
        steps=steps[::-1],
        seconds=None if missing else known,
        known_seconds=known,
        untimed_edges=missing,
    )


def audit(inv, adj, paths, facilities, policy, pair=None):
    edges = inv["edges"]
    closed = set(paths)
    if closed - edges.keys():
        raise ValueError(f"unknown station pathway(s): {sorted(closed - edges.keys())}")
    for facility in facilities:
        ids = [k for k, e in edges.items() if e["facility"] == facility and facility]
        if not ids:
            raise ValueError(f"unknown station facility: {facility!r}")
        closed.update(ids)
    pairs = [(a, b) for a in inv["entrances"] for b in inv["targets"]]
    pairs += [(b, a) for a, b in pairs]
    if pair:
        if pair not in pairs:
            raise ValueError(
                "pair must connect one station entrance and one platform or boarding area"
            )
        pairs = [pair]
    summaries = {
        profile: {
            k: [] for k in ("lost", "gained", "downgraded", "upgraded", "rerouted")
        }
        for profile in ("unrestricted", "step_free")
    }
    results = []
    cache = {}
    for a, b in pairs:
        row = dict(start=a, end=b)
        for profile in summaries:
            routes = {}
            for label, exclusions in [
                ("before", frozenset()),
                ("after", frozenset(closed)),
            ]:
                cache_key = (profile, exclusions, a)
                if cache_key not in cache:
                    cache[cache_key] = search(
                        inv, adj, a, exclusions, profile == "step_free", policy
                    )
                routes[label] = outcome(inv, a, b, cache[cache_key])
            old, new = routes["before"], routes["after"]
            change = "unchanged"
            if "steps" in old and "steps" not in new:
                change = "lost"
            elif "steps" not in old and "steps" in new:
                change = "gained"
            elif old["status"] == "modeled" and new["status"] == "conditional":
                change = "downgraded"
            elif old["status"] == "conditional" and new["status"] == "modeled":
                change = "upgraded"
            elif old.get("steps") != new.get("steps"):
                change = "rerouted"
            if change != "unchanged":
                summaries[profile][change].append([a, b])
            row[profile] = dict(**routes, change=change)
        results.append(row)
    return dict(
        schema="station-thread/1",
        inventory=inv,
        policy=policy,
        closed_pathways=sorted(closed),
        closed_facilities=sorted(set(facilities)),
        changes=summaries,
        pairs=results,
    )


def facility_cuts(inv, adj, policy, depth, pair=None):
    """Enumerate inclusion-minimal named facility failures removing a step-free witness."""
    groups = defaultdict(set)
    for key, edge in inv["edges"].items():
        if edge["facility"]:
            groups[edge["facility"]].add(key)
    ids = sorted(groups)
    count = sum(math.comb(len(ids), size) for size in range(1, min(len(ids), depth) + 1))
    if count > 5000:
        raise ValueError(f"{count} scenarios exceed the 5000-scenario limit; reduce depth")
    pairs = [(e, t) for e in inv["entrances"] for t in inv["targets"]]
    pairs += [(b, a) for a, b in pairs]
    if pair:
        if pair not in pairs:
            raise ValueError("pair must connect an entrance and a platform or boarding area")
        pairs = [pair]
    sources = sorted({a for a, b in pairs})
    base = {a: search(inv, adj, a, set(), True, policy) for a in sources}
    rows = {(a, b): dict(start=a, end=b, baseline=outcome(inv, a, b, base[a])["status"],
                         minimal_cuts=[]) for a, b in pairs}
    for size in range(1, min(len(ids), depth) + 1):
        for group in combinations(ids, size):
            closed = set.union(*(groups[f] for f in group))
            reachable = {a: search(inv, adj, a, closed, True, policy)[0] for a in sources}
            for (a, b), row in rows.items():
                if b not in base[a][0] or b in reachable[a]:
                    continue
                if not any(set(prior).issubset(group) for prior in row["minimal_cuts"]):
                    row["minimal_cuts"].append(list(group))
    return dict(schema="station-thread/facility-cuts/1", station=inv["station"],
                source_sha256=inv["source_sha256"], policy=policy, max_size=depth,
                scenarios=count, facility_pathways={f: sorted(groups[f]) for f in ids},
                pairs=list(rows.values()))


def format_report(result, detail):
    inv = result["inventory"]
    nodes = inv["nodes"]
    edges = inv["edges"]
    print(
        f"{inv['station_name']} [{inv['station']}] | {len(edges)} pathway records | {len(result['pairs'])} directed pairs"
    )
    print("Closed pathways:", ", ".join(result["closed_pathways"]) or "none")
    print("Step-free policy:", json.dumps(result["policy"], sort_keys=True))
    if not result["pairs"]:
        print("Coverage unknown: no entrance/platform pairs in this station.")
    for r in result["pairs"]:
        print(r["start"], "->", r["end"], end="  ")
        for p in ("unrestricted", "step_free"):
            item = r[p]
            print(
                f"{p} {item['before']['status']}→{item['after']['status']} ({item['change']})",
                end="  ",
            )
        print()
        if detail:
            for p in ("unrestricted", "step_free"):
                for phase in ("before", "after"):
                    route = r[p][phase]
                    print(f"  {p} {phase}  {route['status']}")
                    if "steps" not in route:
                        print("    Reached:", ", ".join(route["reached"]))
                        print(
                            "    Boundary:",
                            json.dumps(route["blocked_frontier"], ensure_ascii=False),
                        )
                        if route["incoming_only"]:
                            print(
                                "    Inbound-only boundary links:",
                                ", ".join(route["incoming_only"]),
                            )
                        if route["reasons"]:
                            print("    Survey:", ", ".join(route["reasons"]))
                        continue
                    for step in route["steps"]:
                        e = edges[step["pathway"]]
                        target = nodes[step["end"]]
                        sign = e["reverse_sign" if step["reverse"] else "sign"]
                        print(
                            f"    {step['pathway']} ({e['mode']}) → {step['end']} [{target['level']}] {sign}",
                            ", ".join(step["conditions"]),
                        )
                    print(
                        f"    Time: {route['known_seconds']} reported seconds; {route['untimed_edges']} untimed edges"
                    )
    for p, changes in result["changes"].items():
        print(p, " ".join(f"{k}={len(v)}" for k, v in changes.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "feed", type=Path, help="GTFS directory or ZIP with root-level tables"
    )
    parser.add_argument("station", help="station stop_id")
    parser.add_argument("--pair", nargs=2, metavar=("FROM", "TO"))
    parser.add_argument("--close", action="append", default=[], metavar="PATHWAY")
    parser.add_argument(
        "--close-facility", action="append", default=[], metavar="FACILITY"
    )
    parser.add_argument("--min-width", type=float, default=0.80, metavar="METRES")
    parser.add_argument("--max-slope", type=float, default=0.083, metavar="RATIO")
    parser.add_argument(
        "--inventory",
        action="store_true",
        help="list station endpoints, lift pathway IDs and facilities",
    )
    parser.add_argument("--allow-moving", action="store_true")
    parser.add_argument(
        "--json", action="store_true", help="emit full replayable matrix to stdout"
    )
    parser.add_argument("--facility-cuts", type=int, choices=(1, 2, 3),
                        help="find minimal sets of named facility outages up to this size")
    args = parser.parse_args()
    try:
        if not (
            math.isfinite(args.min_width)
            and args.min_width > 0
            and math.isfinite(args.max_slope)
            and args.max_slope >= 0
        ):
            raise ValueError(
                "width must be finite and positive; slope must be finite and nonnegative"
            )
        inv, adj = load(args.feed, args.station)
        if args.inventory:
            if args.pair or args.close or args.close_facility or args.facility_cuts:
                raise ValueError(
                    "inventory is separate from a pair or outage comparison"
                )
            if args.json:
                print(json.dumps(inv, ensure_ascii=False, indent=2))
                return
            print(f"{inv['station_name']} [{inv['station']}]")
            for family in ("entrances", "targets"):
                for key in inv[family]:
                    n = inv["nodes"][key]
                    print(f"{family:10} {key}  {n['name']}  [{n['level']}]")
            for key, e in inv["edges"].items():
                if e["mode"] == "elevator":
                    print(
                        f"elevator   {key}  {e['start']} → {e['end']}  facility={e['facility'] or 'unspecified'}"
                    )
            return
        policy = dict(
            min_width_m=args.min_width,
            max_slope=args.max_slope,
            allow_moving=args.allow_moving,
        )
        if args.facility_cuts:
            if args.close or args.close_facility:
                raise ValueError("facility cut enumeration starts from all facilities open")
            result = facility_cuts(inv, adj, policy, args.facility_cuts,
                                   tuple(args.pair) if args.pair else None)
            if args.json:
                print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                print(f'{result["scenarios"]} facility combinations, up to {args.facility_cuts} failures')
                for row in result["pairs"]:
                    cuts = ", ".join(" + ".join(c) for c in row["minimal_cuts"])
                    print(f'{row["start"]} → {row["end"]}: {row["baseline"]}; {cuts or "no observed cut"}')
            return
        result = audit(
            inv,
            adj,
            args.close,
            args.close_facility,
            policy,
            tuple(args.pair) if args.pair else None,
        )
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            format_report(result, bool(args.pair))
    except (ValueError, OSError, csv.Error, zipfile.BadZipFile, RuntimeError) as error:
        parser.exit(2, f"station: {error}\n")


if __name__ == "__main__":
    main()
