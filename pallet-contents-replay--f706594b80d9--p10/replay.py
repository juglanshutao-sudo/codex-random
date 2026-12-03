#!/usr/bin/env python3
"""Replay compact EPCIS 2.0 aggregation documents into a serialized packing manifest."""
import argparse
import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from itertools import groupby
from pathlib import Path
from urllib.parse import urlsplit

CONTEXT = "https://ref.gs1.org/standards/epcis/2.0.0/epcis-context.jsonld"
STANDARD_TYPES = {"AggregationEvent", "AssociationEvent", "TransactionEvent", "ObjectEvent", "TransformationEvent"}
TIME = re.compile(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?(Z|[+-](?:0\d|1[0-3]):[0-5]\d|[+-]14:00)")
PREFIX = re.compile(r"[A-Za-z_][\w.-]*")
RESERVED = {"type", "action", "ADD", "DELETE", "OBSERVE", "eventTime", "recordTime", "epcisBody",
            "eventList", "eventID", "parentID", "childEPCs", "childQuantityList", "epcis", "cbv",
            "bizStep", "errorDeclaration", "schemaVersion", "EPCISDocument"} | STANDARD_TYPES


class Invalid(ValueError):
    pass


def instant(value):
    match = TIME.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise Invalid(f"expected a timestamp with UTC offset and 0–9 fractional digits, got {value!r}")
    base, fraction, offset = match.groups()
    local = datetime.fromisoformat(base + ("+00:00" if offset == "Z" else offset))
    utc = local.astimezone(timezone.utc)
    return utc.isoformat(timespec="seconds")[:19] + "." + (fraction or "").ljust(9, "0") + "Z"


def valid_sscc_digits(digits):
    if not re.fullmatch(r"[0-9]{18}", digits):
        return False
    # GS1 modulo-10: the rightmost data digit has weight 3.
    weighted = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(digits[:-1]))
    return (-weighted) % 10 == int(digits[-1])


def instance(value):
    if not isinstance(value, str) or not value or re.search(r"[\s\x00-\x1f*]", value):
        raise Invalid(f"expected an absolute instance URI, got {value!r}")
    uri = urlsplit(value)
    if not uri.scheme or not (uri.netloc or uri.path) or value.lower().startswith(("urn:epc:class:", "urn:epc:idpat:")):
        raise Invalid(f"expected an absolute instance URI, got {value!r}")
    if uri.scheme in ("http", "https"):
        if not uri.hostname:
            raise Invalid(f"expected absolute HTTP(S) URI, got {value!r}")
        # A GS1 Digital Link product instance needs GTIN and serial. A GTIN
        # on its own, or a GTIN+lot, identifies a class.
        segments = uri.path.strip("/").split("/")
        if uri.hostname == "id.gs1.org" and segments[0] == "00":
            if len(segments) != 2 or not valid_sscc_digits(segments[1]):
                raise Invalid(f"invalid SSCC on GS1 resolver: {value!r}")
        for i in range(len(segments)-1):
            if segments[i] == "01" and re.fullmatch(r"\d{14}", segments[i+1]):
                qualifiers = dict(zip(segments[i+2::2], segments[i+3::2]))
                if not qualifiers.get("21"):
                    raise Invalid(f"Digital Link GTIN lacks a serial (AI 21): {value!r}")
                break
    return value


def validate_context(context):
    entries = context if isinstance(context, list) else [context]
    if not entries or entries[0] != CONTEXT:
        raise Invalid("unsupported JSON-LD context: use the pinned GS1 2.0.0 context")
    for mapping in entries[1:]:
        if not isinstance(mapping, dict) or not all(
            PREFIX.fullmatch(k) and k not in RESERVED and isinstance(v, str)
            and v.startswith(("http://", "https://")) and v.endswith(("/", "#"))
            for k, v in mapping.items()
        ):
            raise Invalid("only extension namespace prefixes may follow the standard context")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid(f"duplicate JSON member {key!r}")
        result[key] = value
    return result


def read_doc(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(doc, dict) or doc.get("type") != "EPCISDocument" or doc.get("schemaVersion") != "2.0":
        raise Invalid(f"{path}: expected EPCISDocument with schemaVersion 2.0")
    if "@context" in doc:
        validate_context(doc["@context"])
    body = doc.get("epcisBody")
    if not isinstance(body, dict) or "@context" in body or not isinstance(body.get("eventList"), list):
        raise Invalid(f"{path}: expected epcisBody.eventList with document-level context")
    return body["eventList"]


def collect(paths, cutoff):
    events = {}
    total = later = copies = 0
    for path in paths:
        for i, data in enumerate(read_doc(path)):
            ref = f"{path}#/epcisBody/eventList/{i}"
            try:
                if not isinstance(data, dict) or "@context" in data:
                    raise Invalid("expected compact event object with inherited context")
                when = instant(data.get("eventTime"))
                total += 1
                if when > cutoff:
                    later += 1
                    continue
                if data.get("type") not in STANDARD_TYPES:
                    raise Invalid("unknown event type")
                raw = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                digest = hashlib.sha256(raw.encode()).hexdigest()
                key = instance(data["eventID"]) if "eventID" in data else "sha256:" + digest
                if key in events:
                    if events[key]["digest"] != digest:
                        raise Invalid(f"conflicting payload for event ID {key}")
                    events[key]["locations"].append(ref)
                    copies += 1
                else:
                    events[key] = dict(id=key, time=when, digest=digest, data=data, locations=[ref])
            except (ValueError, TypeError, OverflowError) as exc:
                raise Invalid(f"{ref}: {exc}") from exc
    ordered = sorted(events.values(), key=lambda e: (e["time"], e["id"]))
    return ordered, dict(input_records=total, after_cutoff=later, duplicate_copies=copies,
                         unique_through_cutoff=len(ordered), first=ordered[0]["time"] if ordered else None,
                         last=ordered[-1]["time"] if ordered else None)


def decode(event):
    data = event["data"]
    action = data.get("action")
    if action not in ("ADD", "DELETE", "OBSERVE"):
        raise Invalid("expected ADD, DELETE or OBSERVE")
    parent = instance(data["parentID"]) if "parentID" in data else None
    if parent is None and action != "OBSERVE":
        raise Invalid("ADD/DELETE requires parentID")
    raw = data.get("childEPCs", [])
    quantities = data.get("childQuantityList", [])
    if not isinstance(raw, list) or not isinstance(quantities, list) or any(not isinstance(q, dict) or not q.get("epcClass") for q in quantities):
        raise Invalid("invalid childEPCs or childQuantityList")
    children = sorted({instance(child) for child in raw})
    if not children and not quantities and action != "DELETE":
        raise Invalid(f"{action} needs at least one instance or class child")
    return action, parent, children, quantities


def is_sscc(identifier):
    if identifier.startswith("urn:epc:id:sscc:"):
        return True
    uri = urlsplit(identifier)
    path = uri.path.strip("/").split("/")
    if uri.scheme not in {"http", "https"} or len(path) < 2 or path[-2] != "00":
        return False
    return valid_sscc_digits(path[-1])



@dataclass
class ReplayState:
    edges: dict = field(default_factory=lambda: defaultdict(dict))
    containers: set = field(default_factory=set)
    introduced: set = field(default_factory=set)
    cleared: set = field(default_factory=set)
    journal: list = field(default_factory=list)
    diagnostics: list = field(default_factory=list)
    blocked: bool = False


def replay_groups(events):
    """Yield one mutable state per simultaneous event group, including the empty prefix."""
    state = ReplayState()
    yield None, state
    edges, containers = state.edges, state.containers
    introduced, cleared = state.introduced, state.cleared
    journal, diagnostics = state.journal, state.diagnostics
    def problem(code, **facts):
        diagnostics.append(dict(code=code, **facts))

    for when, group in groupby(events, key=lambda e: e["time"]):
        changes = []
        # Check all mutations at this instant before applying any. UTC order can tie.
        adds, deletes, clears = defaultdict(set), defaultdict(set), set()
        prior_block = state.blocked
        for event in group:
            key, data = event["id"], event["data"]
            entry = dict(event=key, time=event["time"], type=data["type"], sources=sorted(event["locations"]))
            journal.append(entry)
            if data.get("bizStep"):
                entry["biz_step"] = data["bizStep"]
            if data["type"] != "AggregationEvent":
                entry["effect"] = "outside aggregation replay"
                continue
            if "errorDeclaration" in data:
                problem("correction_requires_reconciliation", event=key)
                state.blocked = True
            try:
                action, parent, children, quantities = decode(event)
            except (ValueError, TypeError) as exc:
                raise Invalid(f"{entry['sources'][0]}: {exc}") from exc
            entry.update(action=action, parent=parent, children=children)
            if parent:
                containers.add(parent)
            if quantities:
                problem("class_quantities_excluded", event=key, parent=parent, entries=quantities)
            if action == "ADD":
                adds[parent].update(children)
            elif action == "DELETE":
                deletes[parent].update(children)
                if not children and not quantities:
                    clears.add(parent)
            changes.append((entry, action, parent, children, quantities))
        for parent in sorted(adds):
            conflict = adds[parent] if parent in clears else adds[parent] & deletes[parent]
            if conflict:
                problem("equal_time_order_unknown", parent=parent, children=sorted(conflict),
                        events=[row["event"] for row, action, p, _, _ in changes if p == parent and action != "OBSERVE"])
                state.blocked = True
        if state.blocked:
            for row, *_ in changes:
                row["effect"] = "withheld after blocking issue" if prior_block else "withheld at blocking instant"
            yield when, state
            continue
        # At a tied instant observations describe co-presence; use only strictly prior
        # edges and concurrent additions as evidence, independent of input order.
        for row, action, parent, children, _ in changes:
            if action == "OBSERVE":
                row["effect"] = "observed"
                if parent is None:
                    problem("observed_parent_unknown", event=row["event"], children=children)
                else:
                    missing = set(children) - edges[parent].keys() - adds[parent]
                    if missing:
                        problem("observed_without_pack", event=row["event"], parent=parent, children=sorted(missing))
        # Two deletes at the same instant can describe the same removal. Compare
        # missing evidence with the state before this whole group.
        for row, action, parent, children, _ in changes:
            if action == "DELETE":
                missing = sorted(set(children) - edges[parent].keys())
                if missing:
                    problem("delete_without_pack", event=row["event"], parent=parent, children=missing)
        for row, action, parent, children, quantities in changes:
            if action == "OBSERVE":
                continue
            if action == "ADD":
                if children:
                    introduced.add(parent)
                changed = [child for child in children if child not in edges[parent]]
                for child in changed:
                    edges[parent][child] = row["event"]
                row.update(effect="added", changed=changed)
            else:
                all_children = not children and not quantities
                if all_children:
                    cleared.add(parent)
                remove = sorted(edges[parent]) if all_children else children
                changed = [child for child in remove if child in edges[parent]]
                for child in changed:
                    del edges[parent][child]
                row.update(effect="cleared" if all_children else "removed", changed=changed)

        yield when, state


def snapshot(state, root):
    edges, containers = state.edges, state.containers
    introduced, cleared = state.introduced, state.cleared
    blocked = state.blocked
    diagnostics = list(state.diagnostics)

    def problem(code, **facts):
        diagnostics.append(dict(code=code, **facts))

    tree, leaves = [], []
    parents = defaultdict(set)
    for parent, children in edges.items():
        for child in children:
            parents[child].add(parent)
    if not blocked:
        if root not in introduced and root not in cleared:
            problem("root_without_packing_history", parent=root)
        # Iterative traversal also handles warehouse files with deep hierarchies.
        stack = [(root, [root], [], None)]
        visited = set()
        while stack:
            node, path, sources, incoming = stack.pop()
            if len(parents[node]) > 1:
                problem("multiple_live_parents", child=node, parents=sorted(parents[node]),
                        events=[edges[parent][node] for parent in sorted(parents[node])])
                blocked = True
            if node in path[:-1]:
                problem("cycle", path=path, events=sources)
                blocked = True
                continue
            if node in visited:
                continue
            visited.add(node)
            container = node == root or node in containers or is_sscc(node)
            tree.append(dict(id=node, parent=path[-2] if incoming else None, depth=len(path)-1,
                             packing_event=incoming, kind="container" if container else "serialized leaf"))
            if not container:
                leaves.append(dict(serial=node, path=path, packing_events=sources))
            elif node != root and node not in introduced and node not in cleared:
                problem("container_without_packing_history", parent=node)
            for child, event in sorted(edges.get(node, {}).items(), reverse=True):
                stack.append((child, path+[child], sources+[event], event))
    return dict(root=root, status="blocked" if blocked else ("qualified" if diagnostics else "replayed"),
                tree=[] if blocked else tree, manifest=[] if blocked else leaves, diagnostics=diagnostics)


def project(paths, root, cutoff):
    root, cutoff = instance(root), instant(cutoff)
    events, coverage = collect(paths, cutoff)
    for _, state in replay_groups(events):
        pass
    report = snapshot(state, root)
    report.update(cutoff=cutoff, coverage=coverage, journal=state.journal)
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("documents", nargs="+", help="local EPCISDocument JSON or JSON-LD files")
    p.add_argument("--pallet", required=True, help="instance URI, matched exactly")
    p.add_argument("--at", required=True, help="inclusive eventTime cutoff with UTC offset")
    p.add_argument("--format", choices=["json", "tree", "csv"], default="json")
    args = p.parse_args(argv)
    try:
        report = project(args.documents, args.pallet, args.at)
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"{report['status']}: {len(report['manifest'])} serialized leaves, "
              f"{len(report['diagnostics'])} diagnostics at {report['cutoff']}", file=sys.stderr)
        for issue in report["diagnostics"]:
            print(json.dumps(issue, ensure_ascii=False), file=sys.stderr)
        if report["status"] != "blocked":
            if args.format == "csv":
                writer = csv.writer(sys.stdout, lineterminator="\n")
                writer.writerow(["serial", "path_json", "packing_events_json"])
                for leaf in report["manifest"]:
                    writer.writerow([leaf["serial"], json.dumps(leaf["path"]), json.dumps(leaf["packing_events"])])
            else:
                for node in report["tree"]:
                    pad = "  " * node["depth"]
                    print(f"{pad}{node['id']}  [{node['kind']}]")
    return 3 if report["status"] == "blocked" else 0


if __name__ == "__main__":
    sys.exit(main())
