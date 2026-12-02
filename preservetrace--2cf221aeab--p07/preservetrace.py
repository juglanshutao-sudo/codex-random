#!/usr/bin/env python3
"""Index PREMIS 3 evidence and query bounded object-event neighborhoods."""
import argparse
import csv
import json
import sys
from collections import defaultdict, deque
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.parsers import expat

NS = "{http://www.loc.gov/premis/v3}"
METS = "{http://www.loc.gov/METS/}"
KINDS = ("object", "event", "agent")
TARGETS = {"event": ("object", "agent"), "object": ("event",), "agent": ("event",)}
ATTRIBUTES = {
    "event": ("eventType", "eventDateTime", "eventOutcomeInformation/eventOutcome"),
    "agent": ("agentName", "agentType", "agentVersion"),
    "object": ("originalName",),
}


def read_xml(path):
    # Route Expat events to ElementTree; reject DTDs before entity declarations.
    tree = ET.TreeBuilder()
    parser = expat.ParserCreate(namespace_separator="}")
    def qname(name):
        return "{" + name if "}" in name else name
    def start(name, attrs):
        tree.start(qname(name), {qname(k): v for k, v in attrs.items()})
    def reject_dtd(*_):
        raise ValueError("DOCTYPE is unsupported")
    parser.StartElementHandler = start
    parser.EndElementHandler = lambda name: tree.end(qname(name))
    parser.CharacterDataHandler = tree.data
    parser.StartDoctypeDeclHandler = reject_dtd
    with path.open("rb") as file:
        try:
            parser.ParseFile(file)
        except LookupError as exc:
            raise ValueError(f"unsupported XML encoding: {exc}") from exc
    return tree.close()


def entity_elements(root):
    entities = {NS + k for k in KINDS}
    if root.tag in entities:
        yield root
    elif root.tag == NS + "premis":
        yield from (child for child in root if child.tag in entities)
    elif root.tag == METS + "mets":
        for wrapper in root.iter(METS + "xmlData"):
            for child in wrapper:
                if child.tag in entities or child.tag == NS + "premis":
                    yield from entity_elements(child)
    else:
        raise ValueError("expected PREMIS v3 entity, premis collection or METS document")


def texts(element, path):
    namespaced = "/".join(NS + part for part in path.split("/"))
    return [(node.text or "").strip() for node in element.findall(namespaced)]


def identifier(element, stem):
    parts = [texts(element, stem + suffix) for suffix in ("Type", "Value")]
    if any(len(part) != 1 or not part[0] for part in parts):
        return None
    return [part[0] for part in parts]


class Archive:
    def __init__(self):
        self.nodes = {}
        self.index = defaultdict(list)
        self.links = []
        self.issues = []
        self.incident = defaultdict(list)

    def add(self, path):
        elements = list(entity_elements(read_xml(path)))
        if not elements:
            raise ValueError("document contains no supported PREMIS v3 entities")
        for ordinal, element in enumerate(elements, 1):
            kind = element.tag[len(NS):]
            node = f"{path}#{ordinal}"
            stem = kind + "Identifier"
            ids = []
            for item in element.findall(NS + stem):
                key = identifier(item, stem)
                if key and key not in ids:
                    ids.append(key)
                    self.index[(kind, *key)].append(node)
                elif not key:
                    self.issues.append({"at": node, "code": "malformed-id"})
            if not ids:
                self.issues.append({"at": node, "code": "no-identity"})
            attributes = {p.split("/")[-1]: values for p in ATTRIBUTES[kind]
                          if (values := texts(element, p))}
            self.nodes[node] = dict(kind=kind, identifiers=ids, attributes=attributes)
            for target_kind in TARGETS[kind]:
                stem = "linking" + target_kind.capitalize() + "Identifier"
                for i, item in enumerate(element.findall(NS + stem), 1):
                    key = identifier(item, stem)
                    self.links.append(dict(declared_by=node, field=stem, occurrence=i,
                                           target_kind=target_kind, identifier=key,
                                           roles=texts(item, stem[:-10] + "Role")))

    def finish(self):
        for (kind, *key), locations in sorted(self.index.items()):
            if len(locations) > 1:
                self.issues.append(dict(code="duplicate-identity", kind=kind,
                                        identifier=key, locations=locations))
        for i, link in enumerate(self.links):
            key = link["identifier"]
            options = self.index.get((link["target_kind"], *key), []) if key else []
            status = ("invalid" if key is None else
                      "missing" if not options else
                      "ambiguous" if len(options) > 1 else "resolved")
            link.update(status=status, candidates=options)
            self.incident[link["declared_by"]].append(i)
            if status == "resolved":
                self.incident[options[0]].append(i)
            else:
                self.issues.append(dict(code=status + "-link", at=link["declared_by"],
                                        field=link["field"], occurrence=link["occurrence"]))

    def report(self, query=None, hops=4, direction="both"):
        if not query:
            return dict(nodes=self.nodes, links=self.links, diagnostics=self.issues)
        matches = self.index.get(tuple(query), [])
        if len(matches) != 1:
            raise ValueError(f"query matched {len(matches)} entities: {', '.join(matches)}")
        origin = matches[0]
        distance = {origin: 0}
        queue = deque([origin])
        links = set()
        # With directed queries, only explicit event-side object roles establish
        # a direction. An unqualified reverse declaration cannot establish one.
        approach, leave = ("outcome", "source") if direction == "upstream" else ("source", "outcome")
        while queue:
            here = queue.popleft()
            if distance[here] >= hops:
                continue
            if here != origin and self.nodes[here]["kind"] == "agent":
                continue
            for i in self.incident[here]:
                link = self.links[i]
                if direction != "both":
                    role = leave if here == link["declared_by"] else approach
                    if link["field"] != "linkingObjectIdentifier" or role not in link["roles"]:
                        continue
                links.add(i)
                if link["status"] == "resolved":
                    other = (link["candidates"][0] if link["declared_by"] == here
                             else link["declared_by"])
                    if other not in distance:
                        distance[other] = distance[here] + 1
                        queue.append(other)
        context = {"direction": direction} if direction != "both" else {}
        return dict(**context, origin=origin, hops=hops, distance=distance,
                    nodes={k: self.nodes[k] for k in distance},
                    links=[self.links[i] for i in sorted(links)],
                    diagnostics=[d for d in self.issues if d.get("at") in distance or
                                 any(k in distance for k in d.get("locations", []))])


def csv_report(report):
    # One declaration per row; lists encoded as JSON to preserve field boundaries.
    fields = ("record", "at", "kind", "field", "occurrence", "identifier", "roles",
              "status", "candidates", "attributes", "distance")
    writer = csv.DictWriter(sys.stdout, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    def row(**values):
        writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict))
                         else v for k, v in values.items()})
    for ref, node in report["nodes"].items():
        row(record="entity", at=ref, kind=node["kind"], identifier=node["identifiers"],
            attributes=node["attributes"], distance=report.get("distance", {}).get(ref))
    for link in report["links"]:
        row(record="link", at=link["declared_by"], kind=link["target_kind"],
            **{k: link[k] for k in ("field", "occurrence", "identifier", "roles",
                                    "status", "candidates")})
    for d in report["diagnostics"]:
        row(record="diagnostic", at=d.get("at"), status=d["code"], attributes=d)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--trace", nargs=3, metavar=("KIND", "TYPE", "VALUE"))
    parser.add_argument("--direction", choices=("both", "upstream", "downstream"), default="both",
                        help="with an object trace, follow explicit source/outcome role declarations")
    parser.add_argument("--hops", type=int, default=4, help="maximum reference hops (default 4)")
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    parser.add_argument("--strict", action="store_true", help="exit 1 on diagnostics in report")
    args = parser.parse_args()
    if args.hops < 0:
        parser.error("--hops must be nonnegative")
    if args.direction != "both" and (not args.trace or args.trace[0] != "object"):
        parser.error("directed traversal requires --trace object TYPE VALUE")
    archive = Archive()
    try:
        seen = set()
        for path in args.files:
            canonical = path.resolve()
            if canonical in seen:
                raise ValueError(f"repeated input: {path}")
            seen.add(canonical)
            try:
                archive.add(path)
            except (ValueError, expat.ExpatError) as exc:
                raise ValueError(f"{path}: {exc}") from exc
        archive.finish()
        report = archive.report(args.trace, args.hops, args.direction)
        if args.format == "json":
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            csv_report(report)
        return int(bool(args.strict and report["diagnostics"]))
    except (OSError, ValueError) as exc:
        print(f"preservetrace: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
