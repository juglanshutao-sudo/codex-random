"""Supported ELAN XML profile, graph checks and export."""
import copy
from collections import defaultdict
from xml.etree import ElementTree as X

class Invalid(ValueError):
    pass

STYLES = {None, "Symbolic_Association", "Symbolic_Subdivision", "Included_In", "Time_Subdivision"}
SLOT = "slot/"
ANN = "ann/"


def require(ok, msg):
    if not ok:
        raise Invalid(msg)


def signature(el):
    """Ignore indentation and attribute ordering in structural metadata."""
    return el.tag, sorted(el.attrib.items()), (el.text or "").strip(), [signature(child) for child in el]


def only(el, tags):
    for child in el:
        require(child.tag in tags, f"unsupported element {X.tostring(child, encoding='unicode')[:240]}")


class Document:
    def __init__(self, raw):
        require(len(raw) <= 16 * 1024 * 1024, "EAF exceeds 16 MiB")
        raw.decode("utf-8-sig")
        require(b'\x00' not in raw and b'<!DOCTYPE' not in raw.upper(), "UTF-8 XML without DTD required")
        self.root = root = X.fromstring(raw)
        require(root.tag == "ANNOTATION_DOCUMENT" and root.get("VERSION") in ("2.8","3.0"), "supported VERSION: 2.8 or 3.0")
        only(root, {"HEADER","TIME_ORDER","TIER","LINGUISTIC_TYPE","CONSTRAINT","LOCALE","LANGUAGE","LICENSE"})
        require(len(root.findall("HEADER")) == len(root.findall("TIME_ORDER")) == 1, "need one HEADER and one TIME_ORDER")
        header = root.find("HEADER")
        require(header.get("TIME_UNITS","milliseconds") == "milliseconds", "milliseconds required")
        only(header, {"MEDIA_DESCRIPTOR","PROPERTY"})
        types, self.tiers, self.graph = {}, {}, {}
        for typ in root.findall("LINGUISTIC_TYPE"):
            name, style = typ.get("LINGUISTIC_TYPE_ID"), typ.get("CONSTRAINTS")
            require(name and name not in types and style in STYLES, "unsupported or duplicate type: " + X.tostring(typ,encoding="unicode"))
            require(typ.get("TIME_ALIGNABLE","true") == ("false" if style in ("Symbolic_Subdivision","Symbolic_Association") else "true"), f"inconsistent TIME_ALIGNABLE: {name}")
            require(not ({"CONTROLLED_VOCABULARY_REF","LEXICON_REF","EXT_REF"} & typ.attrib.keys()), f"linked vocabulary or lexicon unsupported: {name}")
            types[name] = style
        # EAF's xs:ID is global for these metadata fields as well as slots/annotations.
        static = [el.attrib[attr] for tag,attr in (("LOCALE","LANGUAGE_CODE"),
                  ("LANGUAGE","LANG_ID"),("CONSTRAINT","STEREOTYPE"))
                  for el in root.findall(tag) if attr in el.attrib]
        require(len(static) == len(set(static)), "duplicate metadata XML ID")
        self.reserved = set(static)
        self.xml_ids = set(static)
        order = root.find("TIME_ORDER")
        only(order, {"TIME_SLOT"})
        for s in order:
            k, val = s.get("TIME_SLOT_ID"), s.get("TIME_VALUE")
            require(val is not None and val.isascii() and val.isdigit(), f"{k}: expected an explicit nonnegative millisecond TIME_VALUE")
            self.add(SLOT, k, {"ms": int(val)})
        for tier in root.findall("TIER"):
            name, typ, parent = tier.get("TIER_ID"), tier.get("LINGUISTIC_TYPE_REF"), tier.get("PARENT_REF")
            require(name and name not in self.tiers and typ in types, f"bad tier or type: {name}")
            require(bool(parent) == bool(types[typ]), f"inconsistent parent on {name}")
            self.tiers[name] = (types[typ], parent)
            only(tier, {"ANNOTATION"})
            for wrap in tier:
                require(len(wrap)==1, f"invalid annotation wrapper in {name}")
                obj = wrap[0]
                ref = obj.tag == "REF_ANNOTATION"
                require(ref or obj.tag == "ALIGNABLE_ANNOTATION", f"unsupported {obj.tag}")
                fields = {"ANNOTATION_REF","PREVIOUS_ANNOTATION"} if ref else {"TIME_SLOT_REF1","TIME_SLOT_REF2"}
                require(set(obj.attrib) <= fields | {"ANNOTATION_ID"}, f"unsupported attribute on {obj.get('ANNOTATION_ID')}")
                require(len(obj)==1 and obj[0].tag=="ANNOTATION_VALUE" and not len(obj[0]), f"invalid value in {name}")
                data = {"tier":name, "kind":obj.tag, "value":obj[0].text or ""}
                data.update({f:obj.get(f) for f in fields if obj.get(f) is not None})
                self.add(ANN, obj.get("ANNOTATION_ID"), data)
        for name in self.tiers:
            seen, target = set(), name
            while target:
                require(target in self.tiers and target not in seen, f"invalid tier hierarchy at {target}")
                seen.add(target)
                target = self.tiers[target][1]
        problems = issues(self.graph, self.tiers)
        require(not problems, "invalid input: " + str(problems[:1]))
        template = copy.deepcopy(root)
        for f in ("DATE","AUTHOR"):
            template.attrib.pop(f, None)
        for container in [template.find("TIME_ORDER"), *template.findall("TIER")]:
            for x in list(container):
                container.remove(x)
        for prop in template.findall("./HEADER/PROPERTY[@NAME='lastUsedAnnotationId']"):
            template.find("HEADER").remove(prop)
        self.signature = signature(template)

    def add(self, prefix, key, value):
        require(key and not any(c.isspace() for c in key), f"missing or invalid identity {key!r}")
        require(key not in self.xml_ids, f"duplicate global XML ID: {key}")
        self.xml_ids.add(key)
        self.graph[prefix+key] = value

    def render(self, graph):
        root = copy.deepcopy(self.root)
        order = root.find("TIME_ORDER")
        for old in list(order): order.remove(old)
        ts = sorted(((v["ms"],k[len(SLOT):]) for k,v in graph.items() if k.startswith(SLOT)))
        for ms, k in ts:
            X.SubElement(order, "TIME_SLOT", TIME_SLOT_ID=k, TIME_VALUE=str(ms))
        anns = [(k[len(ANN):],v) for k,v in sorted(graph.items()) if k.startswith(ANN)]
        for t in root.findall("TIER"):
            for old in list(t): t.remove(old)
            for k,v in anns:
                if v["tier"] != t.get("TIER_ID"): continue
                w = X.SubElement(t, "ANNOTATION")
                attrs = {"ANNOTATION_ID":k, **{f:v[f] for f in sorted(v) if f not in ("kind","tier","value")}}
                el = X.SubElement(w, v["kind"], attrs)
                X.SubElement(el,"ANNOTATION_VALUE").text = v["value"]
        for p in root.findall("./HEADER/PROPERTY[@NAME='lastUsedAnnotationId']"):
            p.text = str(max([int(k[1:]) for k,_ in anns if k.startswith("a") and k[1:].isascii() and k[1:].isdigit()] or [0]))
        X.indent(root)
        return X.tostring(root, encoding="utf-8", xml_declaration=True)


def issues(graph, tiers):
    """Return local constraint witnesses; keys also delimit the repair scope."""
    findings, intervals, groups = [], defaultdict(list), defaultdict(list)
    def report(code, keys):
        item = {"reason":code, "keys":sorted(set(keys))}
        if item not in findings: findings.append(item)
    def slotkeys(v):
        return [SLOT+v.get(f,"") for f in ("TIME_SLOT_REF1","TIME_SLOT_REF2")]
    names = defaultdict(list)
    for key in graph:
        names[key.split("/",1)[1]].append(key)
    for keys in names.values():
        if len(keys) > 1:
            report("global-xml-id", keys)
    for k,v in sorted(graph.items()):
        if k.startswith(SLOT): continue
        tier = v.get("tier")
        style, parent_tier = tiers[tier]
        ref = v["kind"] == "REF_ANNOTATION"
        if ref != (style in ("Symbolic_Association","Symbolic_Subdivision")):
            report("tier-kind", [k]); continue
        if ref:
            parent = ANN+v.get("ANNOTATION_REF","")
            if graph.get(parent,{}).get("tier") != parent_tier:
                report("parent-reference",[k,parent]); continue
            groups[(tier,parent)].append(k)
        else:
            slots = slotkeys(v)
            if any(s not in graph for s in slots):
                report("missing-slot",[k,*slots]); continue
            start,end = [graph[s]["ms"] for s in slots]
            if start >= end:
                report("nonpositive-duration",[k,*slots]); continue
            intervals[tier].append((start,end,k))
    for tier, arr in list(intervals.items()):
        arr.sort()
        for left,right in zip(arr,arr[1:]):
            if left[1] > right[0]:
                report("tier-overlap",[left[2],right[2],*slotkeys(graph[left[2]]),*slotkeys(graph[right[2]])])
        style, parent = tiers[tier]
        if not parent: continue
        bounds = intervals.get(parent,[])
        families = defaultdict(list)
        for s,e,k in arr:
            allowed = [p for p in bounds if p[0] <= s and e <= p[1]]
            if len(allowed) != 1:
                nearby = [p[2] for p in bounds if p[0] < e and s < p[1]]
                report("parent-containment",[k,*slotkeys(graph[k]),*nearby,*[slot for pk in nearby for slot in slotkeys(graph[pk])]])
            else:
                families[allowed[0]].append((s,e,k))
        if style == "Time_Subdivision":
            for (s,e,pk), children in families.items():
                if children[0][0] != s or children[-1][1] != e or any(x[1]!=y[0] for x,y in zip(children,children[1:])):
                    keys = [pk,*[x[2] for x in children]]
                    report("subdivision-gap",[*keys,*[slot for key in keys for slot in slotkeys(graph[key])]])
    for (tier,p), children in groups.items():
        style = tiers[tier][0]
        if style == "Symbolic_Association":
            if len(children)>1 or any("PREVIOUS_ANNOTATION" in graph[c] for c in children):
                report("symbolic-association",children)
            continue
        successors, heads = {}, []
        for c in children:
            prev = graph[c].get("PREVIOUS_ANNOTATION")
            if prev is None: heads.append(c)
            else: successors.setdefault(ANN+prev,[]).append(c)
        seen, todo = set(), list(heads)
        while todo:
            cur = todo.pop()
            if cur not in seen:
                seen.add(cur); todo.extend(successors.get(cur,[]))
        if len(heads)!=1 or len(seen)!=len(children) or any(len(v)>1 for v in successors.values()):
            report("symbolic-order",children)
    return findings
