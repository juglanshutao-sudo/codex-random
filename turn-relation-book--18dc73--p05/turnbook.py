"""Report the evidence behind directed turns in one local OSM XML junction."""
import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
import xml.etree.ElementTree as ET


ROAD = set("motorway trunk primary secondary tertiary motorway_link trunk_link primary_link secondary_link tertiary_link residential unclassified living_street service road track".split())
TURNS = {prefix + suffix for prefix in ("no_", "only_")
         for suffix in ("left_turn", "right_turn", "straight_on", "u_turn")}
ACCESS = ("motorcar", "motor_vehicle", "vehicle", "access")


@dataclass(frozen=True, order=True)
class Arm:
    way: int
    neighbor: int


@dataclass
class Way:
    refs: list
    tags: dict


@dataclass
class Relation:
    id: int
    members: list
    tags: dict


def ident(raw):
    if raw is None:
        raise ValueError("OSM object or reference is missing an ID")
    return int(raw)


def load(source):
    root = ET.parse(source).getroot()
    if root.tag != "osm":
        raise ValueError("expected an OSM XML snapshot with an <osm> root")
    nodes, ways, relations = set(), {}, {}
    for obj in root:
        if obj.tag not in ("node", "way", "relation"):
            continue
        key = ident(obj.get("id"))
        index = {"node": nodes, "way": ways, "relation": relations}[obj.tag]
        if key in index:
            raise ValueError(f"duplicate {obj.tag} {key}: expected a snapshot")
        if obj.tag == "node":
            nodes.add(key)
            continue
        tags = {t.attrib["k"]: t.attrib["v"] for t in obj.findall("tag")}
        if obj.tag == "way":
            ways[key] = Way([ident(nd.get("ref")) for nd in obj.findall("nd")], tags)
        else:
            members = [(m.get("role", ""), m.attrib["type"], ident(m.get("ref")))
                       for m in obj.findall("member")]
            relations[key] = Relation(key, members, tags)
    return nodes, ways, relations


def direction(tags):
    implied = "yes" if (tags.get("junction") == "roundabout" or tags.get("highway") == "motorway") else "no"
    for key in ("oneway:motorcar", "oneway:motor_vehicle", "oneway:vehicle", "oneway"):
        if key in tags:
            value = tags[key]
            break
    else:
        value = implied
    return {"yes": "forward", "1": "forward", "true": "forward",
            "-1": "reverse", "no": "both", "0": "both", "false": "both"}.get(value)


def build_arms(node, nodes, ways, note):
    incoming, outgoing = set(), set()
    nearby = set()
    for wid, way in sorted(ways.items()):
        if node not in way.refs:
            continue
        nearby.add(wid)
        tags = way.tags
        highway = tags.get("highway")
        if highway not in ROAD or tags.get("area") == "yes":
            continue
        access = next((tags[key] for key in ACCESS if key in tags), "yes")
        if access not in {"yes", "permissive", "designated"}:
            note("way", wid, "access_omitted", f"general motorcar access={access}")
            continue
        scope = [key for key in tags if
                 (key.endswith(":conditional") and key.split(":")[0] in {*ACCESS, "oneway"})
                 or (key.endswith((":forward", ":backward")) and key.split(":")[0] in ACCESS
                     and ":lanes" not in key)]
        if scope:
            note("way", wid, "qualified_access", ", ".join(sorted(scope)))
            continue
        travel = direction(tags)
        if travel is None:
            note("way", wid, "unknown_oneway", "unsupported fixed direction")
            continue
        missing = sorted(set(way.refs) - nodes)
        if missing:
            note("way", wid, "missing_nodes", " ".join(map(str, missing)))
        for a, b in zip(way.refs, way.refs[1:]):
            if a == b or node not in (a, b) or a not in nodes or b not in nodes:
                continue
            arm = Arm(wid, b if a == node else a)
            forward, reverse = (outgoing, incoming) if a == node else (incoming, outgoing)
            if travel in ("both", "forward"):
                forward.add(arm)
            if travel in ("both", "reverse"):
                reverse.add(arm)
    return sorted(incoming), sorted(outgoing), nearby


def resolve(rel, node, nearby, ways, incoming, outgoing, note):
    members = defaultdict(list)
    for role, kind, ref in rel.members:
        members[role].append((kind, ref))
    via = members["via"]
    # Explicit via nodes establish scope. If no via node pins the junction,
    # identify malformed/via-way records only when member ways touch it.
    if ("node", node) not in via:
        if any(kind == "node" for kind, _ in via):
            return None
        if not any(kind == "way" and ref in nearby for _, kind, ref in rel.members):
            return None
    def skip(code, detail):
        note("relation", rel.id, code, detail)
        return None
    if via != [("node", node)]:
        return skip("unsupported_via", f"via members {via}")
    if set(members) != {"from", "to", "via"} or any(
        len(members[r]) != 1 or members[r][0][0] != "way" for r in ("from", "to")
    ):
        return skip("bad_members", f"expected one from way and one to way: {rel.members}")
    frm, to = members["from"][0][1], members["to"][0][1]
    missing = sorted({frm, to} - ways.keys())
    if missing:
        return skip("missing_ways", " ".join(map(str, missing)))
    for role, wid in (("from", frm), ("to", to)):
        refs = ways[wid].refs
        if node not in refs:
            return skip("disconnected", f"{role} way {wid} misses node {node}")
        if len(refs) < 2 or refs.count(node) != 1 or node not in (refs[0], refs[-1]):
            return skip("ambiguous_endpoint", f"{role} way {wid}, node {node}")
    tags = rel.tags
    qualifiers = sorted(k for k in tags if k.startswith("restriction:") or
                        k in ("except", "day_on", "day_off", "hour_on", "hour_off"))
    if tags["type"] != "restriction" or qualifiers:
        return skip("qualified_restriction", str({k: tags[k] for k in ["type", *qualifiers]}))
    rule = tags.get("restriction", "")
    if rule not in TURNS:
        return skip("unsupported_value", repr(rule))
    origins = [arm for arm in incoming if arm.way == frm]
    exits = [arm for arm in outgoing if arm.way == to]
    if not origins or not exits:
        return skip("unavailable_direction", f"from way {frm}: {len(origins)} entry, to way {to}: {len(exits)} exit (check access, references and oneway)")
    return origins[0], exits[0], rule


def inspect(source, node):
    nodes, ways, relations = load(source)
    if node not in nodes:
        raise ValueError(f"node {node} is absent from this extract")
    issues = []
    def note(kind, ref, code, detail):
        issues.append({"object": kind, "id": ref, "code": code, "detail": detail})
    incoming, outgoing, nearby = build_arms(node, nodes, ways, note)
    rules = defaultdict(list)
    applied = []
    for rid, rel in sorted(relations.items()):
        typ = rel.tags.get("type", "")
        if typ != "restriction" and not typ.startswith("restriction:"):
            continue
        result = resolve(rel, node, nearby, ways, incoming, outgoing, note)
        if result:
            origin, dest, value = result
            rules[origin].append((rid, dest, value))
            applied.append(rid)
    rows = []
    for origin in incoming:
        for dest in outgoing:
            requires, excludes = [], []
            for rid, target, value in rules[origin]:
                if value.startswith("only_"):
                    (requires if dest == target else excludes).append(rid)
                elif dest == target:
                    excludes.append(rid)
            status = "unopposed"
            if requires and excludes:
                status = "conflict"
            elif requires:
                status = "required"
            elif excludes:
                status = "prohibited"
            rows.append({"via": node, "from_way": origin.way, "from_node": origin.neighbor,
                         "to_way": dest.way, "to_node": dest.neighbor,
                         "reverse_same_edge": origin == dest, "status": status,
                         "requires": requires, "excludes": excludes})
    return {"node": node, "incoming": [asdict(a) for a in incoming],
            "outgoing": [asdict(a) for a in outgoing], "applied_relations": applied,
            "way_names": {wid: ways[wid].tags.get("name", "") for wid in sorted(nearby)},
            "rows": rows, "diagnostics": issues}


FIELDS = ["via", "from_way", "from_node", "to_way", "to_node", "reverse_same_edge",
          "status", "requires", "excludes"]


def diagnostic(item):
    return f"{item['object']}/{item['id']}  {item['code']}  {item['detail']}"


def emit(report, fmt, stream, errors):
    if fmt == "json":
        json.dump(report, stream, ensure_ascii=False, indent=2)
        print(file=stream)
    elif fmt == "csv":
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in report["rows"]:
            writer.writerow(row | {key: " ".join(map(str, row[key])) for key in ("requires", "excludes")})
        for item in report["diagnostics"]:
            print(diagnostic(item), file=errors)
    else:
        print(f"Node {report['node']} | {len(report['incoming'])} incoming × {len(report['outgoing'])} outgoing"
              f" | {len(report['applied_relations'])} evaluated relations", file=stream)
        print("Unopposed = no evaluated relation bars this edge pair.", file=stream)
        for row in report["rows"]:
            print(f"w{row['from_way']}@{row['from_node']} -> w{row['to_way']}@{row['to_node']}"
                  f"  {row['status']}  require={row['requires']} exclude={row['excludes']}", file=stream)
        for item in report["diagnostics"]:
            print(diagnostic(item), file=stream)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", type=Path, help="OSM XML snapshot")
    parser.add_argument("node", type=int, help="junction node ID")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text")
    args = parser.parse_args(argv)
    try:
        report = inspect(args.map, args.node)
        emit(report, args.format, sys.stdout, sys.stderr)
    except (OSError, ValueError, ET.ParseError, KeyError) as err:
        parser.exit(2, f"turnbook: {err}\n")


if __name__ == "__main__":
    main()
