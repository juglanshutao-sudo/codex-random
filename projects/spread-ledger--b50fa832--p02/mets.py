"""Read the page, descriptive, file, and logical layers of one issue METS."""
from collections import Counter, defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET
from urllib.parse import unquote, urlsplit

M = "{http://www.loc.gov/METS/}"
D = "{http://www.loc.gov/mods/v3}"
X = "{http://www.w3.org/1999/xlink}"


def kind(node):
    return node.get("TYPE", "").lower().split(":")[-1]


def clean(values):
    return list(dict.fromkeys(value.strip() for value in values if value and value.strip()))


def pointers(node):
    return clean(ident for ptr in node.findall(M + "fptr") for part in ptr.iter()
                 for ident in part.get("FILEID", "").split())


def probe(href, root):
    if root is None:
        return "unchecked"
    url = urlsplit(href)
    if url.scheme or url.netloc or url.query or url.fragment:
        return "external_or_nonlocal"
    path = (root / unquote(url.path)).resolve()
    if not path.is_relative_to(root) or Path(unquote(url.path)).is_absolute():
        return "outside_root"
    return "present" if path.is_file() else "missing"


def read_issue(path, asset_root=None):
    root = ET.parse(path).getroot()
    if root.tag != M + "mets":
        raise ValueError("expected an issue rooted in the METS namespace")
    ids = [el.get("ID") for el in root.iter() if el.get("ID")]
    repeated = [key for key, n in Counter(ids).items() if n > 1]
    if repeated:
        raise ValueError("duplicate XML IDs: " + ", ".join(repeated))
    if asset_root is not None:
        asset_root = Path(asset_root).resolve()
        if not asset_root.is_dir():
            raise ValueError("asset root must be an existing issue directory")

    files, notices = {}, []
    def group(node, parents=(), use=""):
        use = node.get("USE", use)
        trail = (*parents, node.get("ID") or node.get("USE") or "(unnamed)")
        for f in node.findall(M + "file"):
            fid = f.get("ID")
            if not fid:
                raise ValueError("file element lacks required ID")
            locations = [el.get(X + "href", "") for el in f.findall(M + "FLocat")]
            assets = [{"href": h, "check": probe(h, asset_root)} for h in locations if h]
            files[fid] = dict(file_id=fid, groups=list(trail), use=f.get("USE", use),
                              mime=f.get("MIMETYPE", ""), locations=assets)
            if not assets:
                notices.append("No FLocat for " + fid)
        for g in node.findall(M + "fileGrp"):
            group(g, trail, use)
    for g in root.findall(M + "fileSec/" + M + "fileGrp"):
        group(g)

    descriptions = {s.get("ID"): s for s in root.findall(M + "dmdSec")}
    maps = root.findall(M + "structMap")
    physical = [el for el in maps if kind(el) == "physical"]
    if not physical:
        physical = [el for el in maps if not kind(el) and
                    any(kind(div) == "page" for div in el.iter(M + "div"))]
    if len(physical) != 1:
        raise ValueError("need exactly one PHYSICAL map or one untyped page map")
    pages, owners, div_pages = [], defaultdict(list), {}
    def children(parent):
        divs = parent.findall(M + "div")
        orders = [d.get("ORDER") for d in divs]
        if any(o is not None for o in orders):
            if all(o and o.isascii() and o.isdigit() and int(o)>0 for o in orders) and len(set(map(int,orders))) == len(orders):
                return sorted(divs, key=lambda d: int(d.get("ORDER")))
            notices.append("Incomplete, invalid or repeated sibling ORDER under " +
                           (parent.get("ID") or parent.get("LABEL") or kind(parent)) + "; using document order")
        return divs
    def walk(node, section=""):
        if kind(node) == "section":
            section = node.get("LABEL") or node.get("ORDERLABEL") or section
        if kind(node) != "page":
            start = len(pages)
            for child in children(node):
                walk(child, section)
            if node.get("ID"):
                div_pages[node.get("ID")] = list(range(start + 1, len(pages) + 1))
            return
        slot = len(pages) + 1
        issues, fields = [], defaultdict(list)
        if node.get("ORDERLABEL"):
            fields["label"].append(node.get("ORDERLABEL"))
        if section:
            fields["section"].append(section)
        for ident in node.get("DMDID", "").split():
            desc = descriptions.get(ident)
            if desc is None:
                issues.append("Unknown DMDID " + ident)
                continue
            for part in desc.iter(D + "part"):
                for extent in part.findall(D + "extent"):
                    if extent.get("unit","").lower() in {"pages","page"}:
                        fields["sequence"].append(extent.findtext(D + "start"))
                for detail in part.findall(D + "detail"):
                    dt = detail.get("type","").lower()
                    if dt in {"page number","section","section label"}:
                        field = "label" if dt == "page number" else "section"
                        fields[field].extend(detail.findtext(D + x) for x in ("number","caption","title") if x != "caption" or dt != "page number")
            for original in desc.iter(D + "relatedItem"):
                if original.get("type") == "original":
                    for item in original.findall(D + "identifier"):
                        field = {"reel number":"reel","reel sequence number":"frame"}.get(item.get("type","").lower())
                        if field:
                            fields[field].append(item.text)
            fields["reproduction"].extend(n.text for n in desc.iter(D+"note") if n.get("type")=="noteAboutReproduction")
        result = {}
        for k in ("sequence","label","section","reel","frame","reproduction"):
            vals = clean(fields[k])
            if len(vals) > 1:
                issues.append(f"Conflicting {k}: " + " | ".join(vals))
            result[k] = vals[0] if len(vals) == 1 else ""
        if result["sequence"] and result["sequence"] != str(slot):
            issues.append(f"MODS page extent {result['sequence']} disagrees with issue position {slot}")
        refs = pointers(node)
        if not refs:
            issues.append("No physical file pointers")
        assets = []
        for fid in refs:
            owners[fid].append(slot)
            if fid not in files:
                issues.append("Unknown FILEID " + fid)
                continue
            a = files[fid]
            assets.append(a)
            if not a["locations"]:
                issues.append("No file location for " + fid)
            for loc in a["locations"]:
                if loc["check"] not in {"unchecked","present"}:
                    issues.append(f"{fid} {loc['check']}: {loc['href']}")
        pages.append(dict(position=slot, div_id=node.get("ID",""), order=node.get("ORDER",""),
                          dmd_ids=node.get("DMDID","").split(), file_ids=refs, assets=assets,
                          logical=[], issues=issues, **result))
        if node.get("ID"):
            div_pages[node.get("ID")] = [slot]
    walk(physical[0])
    if not pages:
        raise ValueError("no physical page divisions")
    for fid, slots in owners.items():
        if len(slots) > 1:
            for slot in slots:
                pages[slot-1]["issues"].append(f"{fid} shared by physical positions {slots}")

    links = defaultdict(list)
    for link in root.findall(M+"structLink/"+M+"smLink"):
        a, b = link.get(X+"from"), link.get(X+"to")
        if a in div_pages:
            links[b].extend(div_pages[a])
        elif b in div_pages:
            links[a].extend(div_pages[b])
        else:
            notices.append(f"Unresolved structural link {a} → {b}")
    logical_refs = set()
    def logical(node, trail):
        label = node.get("LABEL") or node.get("ID") or kind(node) or "(unnamed)"
        trail = trail + [label]
        refs = pointers(node)
        logical_refs.update(refs)
        explicit = set(links.get(node.get("ID"), []))
        by_file = {slot for fid in refs for slot in owners.get(fid, [])}
        for fid in refs:
            if fid not in owners:
                notices.append(f"Logical FILEID {fid} has no physical page: {' / '.join(trail)}")
        if explicit and by_file and explicit != by_file:
            notices.append("Conflicting logical link and file evidence: " + " / ".join(trail))
        for slot in sorted(explicit | by_file):
            pages[slot-1]["logical"].append(dict(path=trail, div_id=node.get("ID",""),
                    evidence=(["smLink"] if slot in explicit else []) +
                             [f"FILEID {fid}" for fid in refs if slot in owners.get(fid,[])]))
        for child in node.findall(M+"div"):
            logical(child, trail)
    for sm in maps:
        if kind(sm) == "logical":
            for div in sm.findall(M+"div"):
                logical(div, [])
    for fid in sorted(files.keys() - owners.keys()):
        notices.append("File has no physical page: " + fid)
    return dict(title=root.get("LABEL") or Path(path).name, pages=pages,
                files=list(files.values()), notices=notices)
