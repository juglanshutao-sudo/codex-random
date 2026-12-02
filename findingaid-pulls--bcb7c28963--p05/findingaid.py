"""Read the descriptive tree and resolve the separate physical container graph."""
from collections import defaultdict
from dataclasses import dataclass, field
import re
import xml.etree.ElementTree as ET


NS = "{http://ead3.archivists.org/schema/}"
COMPONENT = re.compile(r"c(?:0[1-9]|1[0-2])?$")
OUTER_TYPES = {"box", "carton", "case", "oversize box"}


def text(node):
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


class Problem(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


class LocalTree(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise Problem("DOCTYPE", "Provide a standalone EAD3 export without a DTD.")


@dataclass
class Component:
    key: str
    identifier: str
    title: str
    unitids: list
    level: str
    otherlevel: str
    parent: str
    restrictions: list
    children: list = field(default_factory=list)
    containers: list = field(default_factory=list)


    @property
    def call_number(self):
        return self.unitids[0]["value"] if self.unitids else ""

    def source(self):
        return {"component": self.key, "id": self.identifier, "level": self.level,
                "otherlevel": self.otherlevel, "title": self.title, "unitids": self.unitids}


@dataclass
class Container:
    owner: str
    identifier: str
    physical_id: str
    kind: str
    indicator: str
    parents: tuple


class FindingAid:
    def __init__(self, file):
        root = ET.parse(file, parser=ET.XMLParser(target=LocalTree())).getroot()
        archdesc = root.find(NS + "archdesc")
        if root.tag != NS + "ead" or archdesc is None:
            raise Problem("FORMAT", "Expected an EAD3 ead element with archdesc.")
        self.units = {}
        self.containers = []
        self.ids = defaultdict(list)
        self.id_count = defaultdict(int)
        for node in root.iter():
            if node.get("id"):
                self.id_count[node.get("id")] += 1
        did = archdesc.find(NS + "did")
        self.repository = text(did.find(NS + "repository")) if did is not None else ""
        self.recordid = text(root.find(NS + "control/" + NS + "recordid"))
        todo = [(archdesc, "@0", "")]
        while todo:
            node, key, parent = todo.pop()
            did = node.find(NS + "did")
            def did_text(name):
                return text(did.find(NS + name)) if did is not None else ""
            restrictions = [text(n) for n in node.findall(NS + "accessrestrict") if text(n)]
            numbers = []
            for unitid in [] if did is None else did.findall(NS + "unitid"):
                number = {"value": text(unitid)}
                for attr in ("localtype", "label", "identifier", "countrycode", "repositorycode"):
                    if unitid.get(attr):
                        number[attr] = unitid.get(attr)
                numbers.append(number)
            unit = Component(key, node.get("id", ""), did_text("unittitle"), numbers,
                             node.get("level", ""), node.get("otherlevel", ""), parent, restrictions)
            self.units[key] = unit
            if parent:
                self.units[parent].children.append(key)
            if unit.identifier:
                self.ids[unit.identifier].append(("component", key))
            for item in [] if did is None else did.findall(NS + "container"):
                container = Container(key, item.get("id", ""), item.get("containerid", "").strip(),
                                      item.get("localtype", "").strip(), text(item),
                                      tuple((item.get("parent") or "").split()))
                index = len(self.containers)
                self.containers.append(container)
                unit.containers.append(index)
                if container.identifier:
                    self.ids[container.identifier].append(("container", index))
            if key == "@0":
                children = [child for dsc in node.findall(NS + "dsc") for child in dsc]
            else:
                children = list(node)
            children = [c for c in children if c.tag.startswith(NS) and COMPONENT.fullmatch(c.tag[len(NS):])]
            for i, child in reversed(list(enumerate(children, 1))):
                child_key = f"@{i}" if key == "@0" else f"{key}.{i}"
                todo.append((child, child_key, key))

    def ancestry(self, key):
        items = []
        while key:
            unit = self.units[key]
            items.append(unit)
            key = unit.parent
        return list(reversed(items))

    def select(self, value):
        if value in self.units:
            return value
        hits = [key for kind, key in self.ids.get(value, ()) if kind == "component"]
        if len(hits) == 1 and self.id_count[value] == 1:
            return hits[0]
        if hits:
            raise Problem("AMBIGUOUS_SELECTOR", f"Repeated component id {value!r}; use a listed @path.")
        raise Problem("UNKNOWN_SELECTOR", f"No component {value!r}. Use the list command.")

    def path_label(self, key):
        return " / ".join(u.title or u.identifier or u.key for u in self.ancestry(key))

    def parent_of(self, index):
        c = self.containers[index]
        if len(c.parents) > 1:
            raise Problem("MULTIPLE_PARENTS", f"{c.kind} {c.indicator} names parents {' '.join(c.parents)}.")
        if c.parents:
            target = c.parents[0]
            hits = self.ids.get(target, [])
            if self.id_count.get(target, 0) > 1:
                raise Problem("DUPLICATE_ID", f"Parent id {target!r} occurs more than once.")
            if len(hits) != 1 or hits[0][0] != "container":
                raise Problem("BROKEN_PARENT", f"Parent {target!r} does not resolve to a container.")
            return hits[0][1], "idref"
        # The EAD3 tag library also illustrates a single box and unlinked folders in one did.
        if c.kind.casefold() == "folder":
            boxes = [i for i in self.units[c.owner].containers
                     if self.containers[i].kind.casefold() in OUTER_TYPES]
            if len(boxes) == 1:
                return boxes[0], "same-did"
            raise Problem("UNPLACED_FOLDER", f"Folder {c.indicator!r} has {len(boxes)} possible enclosing boxes in its did.")
        return None, ""

    def paths(self, unit):
        paths = []
        used_parents = set()
        for index in unit.containers:
            path, methods, seen = [], [], set()
            current = index
            while current is not None:
                if current in seen:
                    raise Problem("CYCLE", f"Container cycle through {self.containers[current].identifier!r}.")
                seen.add(current)
                c = self.containers[current]
                if not c.indicator and not c.physical_id:
                    raise Problem("EMPTY_CONTAINER", "A container lacks both an indicator and a physical id.")
                path.append(current)
                current, method = self.parent_of(current)
                if current is not None:
                    used_parents.add(current)
                    methods.append(method)
            paths.append((list(reversed(path)), list(reversed(methods))))
        return [(p, m) for p, m in paths if p[-1] not in used_parents]

    def label_scope(self, key):
        series = "@0"
        accessions = []
        for unit in self.ancestry(key):
            if unit.level in ("series", "fonds") or unit.otherlevel.casefold() == "accession":
                series = unit.key
            for number in unit.unitids:
                if number.get("localtype", "").casefold() in ("accession", "accessionnumber"):
                    value = (number["value"], number.get("identifier", ""))
                    if any(value) and value not in accessions:
                        accessions.append(value)
        return series, tuple(accessions)


def make_slip(aid, selectors, *, exact=False, trust_labels=False):
    requested = list(dict.fromkeys(selectors))
    targets = defaultdict(list)
    issues = []
    for selector in requested:
        try:
            selected = aid.select(selector)
        except Problem as error:
            issues.append({"selector": selector, "code": error.code, "detail": str(error)})
            continue
        todo = [selected]
        while todo:
            key = todo.pop()
            unit = aid.units[key]
            if unit.containers or exact or not unit.children:
                targets[key].append(selector)
            if not exact:
                todo.extend(reversed(unit.children))

    # Identity collisions are checked against the whole finding aid, including unselected units.
    labels = defaultdict(list)
    physical = defaultdict(set)
    for i, c in enumerate(aid.containers):
        if c.parents or c.kind.casefold() == "folder":
            continue
        label = (aid.label_scope(c.owner), c.kind.casefold(), c.indicator)
        labels[label].append(i)
        if c.physical_id:
            physical[c.physical_id].add(label[1:])
    pulls = {}
    for key in aid.units:
        if key not in targets:
            continue
        unit = aid.units[key]
        ancestry = aid.ancestry(key)
        source = {"component": key, "id": unit.identifier, "title": unit.title,
                  "unitid": unit.call_number, "description_path": aid.path_label(key),
                  "selected_by": targets[key], "source_path": [u.source() for u in ancestry],
                  "access_notes": [note for u in ancestry for note in u.restrictions]}
        try:
            if not unit.containers:
                raise Problem("NO_CONTAINER", "This component has no local container statement.")
            resolved = []
            for path, methods in aid.paths(unit):
                top = aid.containers[path[0]]
                label = (aid.label_scope(top.owner), top.kind.casefold(), top.indicator)
                if top.physical_id:
                    if len(physical[top.physical_id]) > 1:
                        raise Problem("PHYSICAL_CONFLICT", f"Conflicting type or indicator for {top.physical_id!r}.")
                    identity = ("physical", top.physical_id)
                elif len(labels[label]) == 1:
                    identity = ("declaration", path[0])
                elif trust_labels and not any(aid.containers[i].physical_id for i in labels[label]):
                    identity = ("series-label",) + label
                else:
                    raise Problem("AMBIGUOUS_LABEL", f"Repeated {top.kind} {top.indicator!r} in scope {label[0][0]}; verify the physical id.")
                trail = [{"type": aid.containers[i].kind, "indicator": aid.containers[i].indicator,
                          "physical_id": aid.containers[i].physical_id,
                          "declaration": aid.containers[i].identifier, "owner": aid.containers[i].owner}
                         for i in path]
                resolved.append((identity, trail, methods, top.owner))
        except Problem as error:
            issues.append(dict(source, code=error.code, detail=str(error)))
            continue
        for identity, trail, methods, owner in resolved:
            if identity not in pulls:
                pulls[identity] = {"type": trail[0]["type"], "indicator": trail[0]["indicator"],
                                   "physical_id": trail[0]["physical_id"], "identity_basis": identity[0],
                                   "locations": []}
            location = dict(source, containers=trail, links=methods)
            if owner != key:
                location["physical_source_path"] = [u.source() for u in aid.ancestry(owner)]
            pulls[identity]["locations"].append(location)
    collection = aid.units["@0"]
    return {"schema": "findingaid-pulls/1", "collection": {"recordid": aid.recordid,
            "unitid": collection.call_number, "title": collection.title, "repository": aid.repository},
            "selections": requested, "ready": not issues, "pulls": list(pulls.values()), "issues": issues}
