"""Inspect SCORM launch routes and declared package members. Requires only Python 3.10+."""
import argparse
import csv
from collections import Counter, defaultdict, deque
import json
from pathlib import PurePosixPath
import re
import stat
import sys
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile
import zlib

XML_BASE = "{http://www.w3.org/XML/1998/namespace}base"
CP = {"", "http://www.imsproject.org/xsd/imscp_rootv1p1p2",
      "http://www.imsglobal.org/xsd/imscp_v1p1", "http://www.imsproject.org/xsd/imscp_rootv1p1p3"}
ADL = ("http://www.adlnet.org/xsd/adlcp_rootv1p2", "http://www.adlnet.org/xsd/adlcp_v1p3")
MB = 1024 * 1024
READ_ERRORS = (BadZipFile, OSError, RuntimeError, EOFError, NotImplementedError, zlib.error, ValueError)


class Problem(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class ManifestTree(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise Problem("unsupported_xml", "DTD declarations are outside the package profile")


def resolve(base, href):
    """Resolve a URI relative to the package root, retaining suffixes for launch display."""
    if not href or any(ord(c) < 32 or ord(c) == 127 for c in href) or "\\" in href:
        raise Problem("invalid_path", f"Empty or invalid URI {href!r}")
    try:
        p, parent = urlsplit(href), urlsplit(base)
    except ValueError as exc:
        raise Problem("invalid_path", str(exc)) from exc
    # RFC 3986 §5.2.2 distinguishes an undefined query from a defined empty
    # query. urlsplit alone does not. Preserve the original encoded suffix.
    before_fragment, fragment_mark, fragment = href.partition("#")
    _, query_mark, query = before_fragment.partition("?")
    if not (p.scheme or p.netloc or p.path or query_mark):
        _, query_mark, query = base.partition("#")[0].partition("?")
    suffix = query_mark + query + fragment_mark + fragment
    if p.scheme or p.netloc or parent.scheme or parent.netloc:
        uri = urljoin(base, href)
        parts = urlsplit(uri)
        if parts.scheme.lower() not in {"http","https",""} or not parts.netloc:
            raise Problem("invalid_path", f"Unsupported launch URI {uri!r}")
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", "")) + suffix
    if "//" in p.path or p.path.startswith("/") or re.search(r"%(?![0-9a-fA-F]{2})", p.path):
        raise Problem("invalid_path", f"Invalid package-relative name {href!r}")
    if not p.path:
        return parent.path + suffix
    # Keep URI segments encoded until the final ZIP lookup. Validate decoded segments
    # during traversal so an encoded dot or slash cannot change the route afterward.
    stack = parent.path.split("/")[:-1] if parent.path else []
    trailing = p.path.endswith("/")
    segments = p.path.split("/")
    for idx, segment in enumerate(segments):
        try:
            part = unquote(segment, encoding="utf-8", errors="strict")
        except UnicodeError as exc:
            raise Problem("invalid_path", f"Invalid UTF-8 escape in {href!r}") from exc
        if any(ord(c) < 32 or ord(c) == 127 or c in "/\\" for c in part):
            raise Problem("invalid_path", f"Invalid escaped segment in {href!r}")
        if part in {".",".."} and idx == len(segments) - 1:
            trailing = True
        if part in {"","."}:
            continue
        if part == "..":
            if not stack:
                raise Problem("invalid_path", f"Path escapes package root: {href!r} from {base!r}")
            stack.pop()
        else:
            stack.append(segment)
    path = "/".join(stack) + ("/" if stack and trailing else "")
    return path + suffix


def activity_launch(resource_uri, parameters, *, scorm_2004):
    """Combine item parameters with a resolved resource URI, preserving encoded text."""
    parameters = parameters.lstrip("?&")
    if not resource_uri or not parameters:
        return resource_uri

    if scorm_2004:
        # CAM Illustration 3-32 tests the complete URI and appends literally.
        if parameters.startswith("#"):
            return resource_uri if "#" in resource_uri else resource_uri + parameters
        separator = "&" if "?" in resource_uri else "?"
        return resource_uri + separator + parameters

    # Preserve this tool's query-before-fragment policy for legacy packages.
    target, resource_hash, resource_fragment = resource_uri.partition("#")
    query, item_hash, item_fragment = parameters.partition("#")
    if query:
        separator = "&" if "?" in target else "?"
        target += separator + query

    if resource_hash:
        return target + resource_hash + resource_fragment
    return target + item_hash + item_fragment


class Archive:
    def __init__(self, zip_file):
        self.zip = zip_file
        self.files, self.dirs, self.checked = {}, set(), {}
        self.folded = {}
        infos = zip_file.infolist()
        if len(infos) > 50000:
            raise Problem("limit", "More than 50,000 ZIP entries")
        self.remaining = 1024 * MB
        seen = set()
        for info in infos:
            name = info.filename[:-1] if info.is_dir() else info.filename
            if (not name or name.startswith("/") or "\\" in name or
                    any(s in {"", ".", ".."} for s in name.split("/")) or
                    info.orig_filename != info.filename or stat.S_ISLNK(info.external_attr >> 16)):
                raise Problem("invalid_member", f"Noncanonical or symbolic ZIP entry {info.orig_filename!r}")
            if name in seen:
                raise Problem("ambiguous_member", f"Duplicate file/directory name {name!r}")
            seen.add(name)
            for parent in PurePosixPath(name).parents:
                if str(parent) != ".":
                    self.dirs.add(str(parent))
            if info.is_dir():
                self.dirs.add(name)
            else:
                self.files[name] = info
                self.folded.setdefault(name.casefold(), []).append(name)
        both = self.files.keys() & self.dirs
        if both:
            raise Problem("ambiguous_member", f"Name used as file and directory: {min(both)!r}")

    def manifest(self):
        key = "imsmanifest.xml"
        if key not in self.files:
            other = [p for p in self.files if p.rsplit("/",1)[-1].casefold() == key]
            if other:
                raise Problem("misplaced_manifest", f"Expected root {key!r}, found {other[:5]!r}")
            raise Problem("missing_manifest", f"No root {key!r}")
        if self.files[key].file_size > 4 * MB:
            raise Problem("limit","Manifest exceeds 4 MiB")
        try:
            return self.zip.read(self.files[key])
        except READ_ERRORS as exc:
            raise Problem("unreadable_file", f"{key}: {exc}") from exc

    def witness(self, path):
        if path in self.checked:
            return self.checked[path]
        result = self.check_file(path)
        self.checked[path] = result
        return result

    def check_file(self, path):
        if not path or path.endswith("/") or path in self.dirs:
            return "directory_target", f"Expected file, got directory {path!r}"
        if path not in self.files:
            case = self.folded.get(path.casefold(), [])
            return "missing_file", f"Missing {path!r}" + (f". Check case: {case!r}" if case else "")
        size = self.files[path].file_size
        if size > 256 * MB or size > self.remaining:
            return "limit", f"Reading {path!r} would exceed inspection limits"
        self.remaining -= size
        try:
            with self.zip.open(self.files[path]) as src:
                while src.read(MB):
                    pass
        except READ_ERRORS as exc:
            return "unreadable_file", f"Cannot read {path!r}: {exc}"
        return "present", ""


def new_report():
    return {"schema_version":1,"package_id":"","scorm_version":"","default_organization":"",
            "organizations":[],"activities":[],"resources":{},"diagnostics":[],"summary":{}}


class Inspector:
    def __init__(self, archive, report):
        self.archive, self.report = archive, report
        self.resources = report["resources"]
        self.error_routes = {}
        self.remote = set()
        self.closures = {}
        self.count = 0

    def issue(self, code, where, detail, resource=None, severity="error"):
        self.report["diagnostics"].append(dict(code=code, severity=severity, where=where, message=detail))
        index = len(self.report["diagnostics"]) - 1
        if resource and severity == "error":
            self.error_routes.setdefault(resource, (None, index))
        return index

    def walk(self, xml):
        root = ET.fromstring(xml, parser=ET.XMLParser(target=ManifestTree()))
        ns, _, name = root.tag.rpartition("}")
        self.ns = ns[1:] if ns else ""
        if name != "manifest" or self.ns not in CP:
            raise Problem("invalid_manifest", f"Unrecognized IMS manifest root {root.tag}")
        tag = self.tag
        self.report["package_id"] = root.get("identifier","")
        self.report["scorm_version"] = root.findtext(f"{tag('metadata')}/{tag('schemaversion')}", "")
        bases, ids = {}, set()
        todo = [(root,"",0)]
        while todo:
            node, base, depth = todo.pop()
            if depth > 200 or len(bases) >= 20000:
                raise Problem("limit","Manifest exceeds 200 levels or 20,000 elements")
            if node is not root and node.tag==tag("manifest"):
                raise Problem("submanifest", "Embedded submanifests require a separate manifest scope")
            if node.tag in {tag(t) for t in ("manifest","resource","organization","item")}:
                ident=node.get("identifier","")
                if not ident:
                    raise Problem("missing_identifier",f"Missing identifier on {node.tag}")
                if ident in ids:
                    raise Problem("duplicate_identifier", f"Multiple declarations for {ident!r}")
                ids.add(ident)
            if node.get(XML_BASE):
                try:
                    base=resolve(base,node.get(XML_BASE))
                except Problem as exc:
                    raise Problem(exc.code,f"xml:base on {node.get('identifier',node.tag)}: {exc}") from exc
            bases[node]=base
            todo.extend((child,base,depth+1) for child in reversed(node))
        self.bases = bases
        resource_nodes = root.findall(f"{tag('resources')}/{tag('resource')}")
        for node in resource_nodes:
            self.resource(node)
        if len(self.resources)>2000:
            raise Problem("limit","More than 2,000 resources")
        version = self.report["scorm_version"].strip().casefold()
        self.scorm_2004 = version.split()[:1] == ["2004"] or version in {"cam 1.3", "1.3"}
        if not version:
            self.scorm_2004 = any(
                f"{{{ADL[1]}}}scormType" in node.attrib
                for node in resource_nodes
            )
        self.validate_graph()
        self.index_error_routes()
        orgs = root.findall(tag("organizations"))
        if len(orgs)!=1 or not orgs[0].findall(tag("organization")):
            raise Problem("invalid_organizations", "Expected one organizations with course organizations")
        default = orgs[0].get("default","")
        self.report["default_organization"] = default
        organizations = orgs[0].findall(tag("organization"))
        if default not in [o.get("identifier") for o in organizations]:
            self.issue("invalid_default","organizations",f"Default organization {default!r} is missing")
        for org in organizations:
            self.organization(org)

    def tag(self,name):
        return "{"+self.ns+"}"+name if self.ns else name

    def route(self,node,rid,role):
        href=node.get("href","")
        data=dict(href=href,uri="",path=None,status="invalid")
        where=f"{rid}/{role}"
        try:
            uri=resolve(self.bases[node],href)
        except Problem as exc:
            self.issue(exc.code,where,str(exc),rid)
            return data
        data["uri"]=uri
        parts=urlsplit(uri)
        if parts.scheme or parts.netloc:
            data["status"]="external"
            self.remote.add(rid)
        else:
            path=unquote(parts.path)
            status,reason=self.archive.witness(path)
            data.update(path=path,status=status)
            if reason:
                self.issue(status,where,reason,rid)
        return data

    def resource(self,node):
        rid=node.get("identifier")
        kind=next((node.get("{"+ns+"}"+k) for ns in ADL for k in ["scormType","scormtype"]
                   if node.get("{"+ns+"}"+k)), "unspecified")
        target=self.route(node,rid,"launch") if "href" in node.attrib else None
        files=[self.route(f,rid,f"file[{i}]") for i,f in enumerate(node.findall(self.tag("file")),1)]
        deps=[d.get("identifierref","") for d in node.findall(self.tag("dependency"))]
        self.resources[rid]=dict(kind=kind,launch=target,files=files,dependencies=deps,referrers=[])

    def validate_graph(self):
        colors={}
        for start in self.resources:
            if colors.get(start):
                continue
            path, positions, stack=[], {}, [(start,False)]
            while stack:
                rid,leave=stack.pop()
                if leave:
                    colors[rid]=2
                    positions.pop(rid)
                    path.pop()
                    continue
                if colors.get(rid)==1:
                    cycle=path[positions[rid]:]
                    self.issue("dependency_cycle", path[-1], " -> ".join(cycle + [rid]), path[-1])
                    continue
                if colors.get(rid)==2:
                    continue
                colors[rid]=1
                positions[rid]=len(path)
                path.append(rid)
                stack.append((rid,True))
                for dep in reversed(self.resources[rid]["dependencies"]):
                    if dep in self.resources:
                        stack.append((dep,False))
                    else:
                        self.issue("unknown_dependency",rid,f"Unknown dependency {dep!r}",rid)

    def index_error_routes(self):
        """Point upstream callers toward their nearest declaration with an error."""
        callers = defaultdict(list)
        for caller, resource in self.resources.items():
            for dependency in resource["dependencies"]:
                callers[dependency].append(caller)
        # All direct failures start at distance zero. Manifest/diagnostic order
        # breaks ties. No cycle enumeration or per-activity graph search needed.
        queue = deque(self.error_routes)
        while queue:
            target = queue.popleft()
            _, index = self.error_routes[target]
            for caller in callers[target]:
                if caller not in self.error_routes:
                    self.error_routes[caller] = (target, index)
                    queue.append(caller)

    def failure_witness(self, resource):
        path = [resource]
        next_resource, index = self.error_routes[resource]
        while next_resource is not None:
            path.append(next_resource)
            next_resource, _ = self.error_routes[next_resource]
        return {"resource_path": path, "diagnostic_index": index}

    def closure(self,start):
        if start not in self.closures:
            ordered,seen,stack=[],set(),[start]
            while stack:
                rid=stack.pop()
                if rid in seen or rid not in self.resources:
                    continue
                seen.add(rid)
                ordered.append(rid)
                stack.extend(reversed(self.resources[rid]["dependencies"]))
            self.closures[start]=ordered
        return self.closures[start]

    def organization(self,org):
        oid=org.get("identifier")
        self.report["organizations"].append(dict(id=oid,title=org.findtext(self.tag("title"),"")))
        stack=[(n,[]) for n in reversed(org.findall(self.tag("item")))]
        while stack:
            item,parents=stack.pop()
            iid=item.get("identifier")
            trail=parents+[iid]
            children=item.findall(self.tag("item"))
            stack.extend((n,trail) for n in reversed(children))
            rid=item.get("identifierref")
            a=dict(organization=oid,item=iid,trail=trail,title=item.findtext(self.tag("title"),""),
                   resource=rid,kind="container",launch=None,closure=[],status="container")
            parameters = item.get("parameters", "")
            if "parameters" in item.attrib:
                a["parameters"] = parameters
            self.report["activities"].append(a)
            if rid is None:
                continue
            where=f"{oid}/{iid}"
            if rid not in self.resources:
                index = self.issue("unknown_resource", where, f"Unknown identifierref {rid!r}")
                a.update(kind="unknown", status="blocked", blocked_by={"resource_path": [], "diagnostic_index": index})
                continue
            res=self.resources[rid]
            closure=self.closure(rid)
            self.count+=len(closure)
            if self.count>250000:
                raise Problem("limit","More than 250,000 activity × resource references")
            for dep in closure:
                self.resources[dep]["referrers"].append(where)
            launch=res["launch"]
            status="blocked"
            if launch is None:
                index = self.issue("missing_launch", where, f"Activity resource {rid!r} has no launch href")
                a["blocked_by"] = {"resource_path": [rid], "diagnostic_index": index}
            elif rid in self.error_routes:
                a["blocked_by"] = self.failure_witness(rid)
            else:
                if launch["status"] == "external":
                    status = "external"
                elif self.remote.intersection(closure):
                    status = "external_dependency"
                    self.issue("external_dependency", where, "Local launch references an external resource", severity="warning")
                else:
                    status = "ready"
            uri = activity_launch(launch["uri"], parameters, scorm_2004=self.scorm_2004) if launch else None
            a.update(kind=res["kind"],launch=uri,closure=closure,status=status)


def inspect(source):
    report=new_report()
    try:
        with ZipFile(source) as z:
            archive=Archive(z)
            Inspector(archive,report).walk(archive.manifest())
    except Problem as exc:
        # A fatal structural error makes partial routes unsuitable for a release decision.
        report=new_report()
        report["diagnostics"].append(dict(code=exc.code,severity="error",where="package",message=str(exc)))
    except (ET.ParseError, LookupError) as exc:
        report["diagnostics"].append(dict(code="invalid_xml",severity="error",where="imsmanifest.xml",message=str(exc)))
    except READ_ERRORS as exc:
        report["diagnostics"].append(dict(code="unreadable_package",severity="error",where="package",message=str(exc)))
    counts=Counter(a["status"] for a in report["activities"])
    report["summary"]=dict(activities=len(report["activities"]),resources=len(report["resources"]),
                           statuses=dict(counts),errors=sum(d["severity"]=="error" for d in report["diagnostics"]))
    return report


def display_text(report):
    print(f"Course Crate  |  {report['package_id']}  |  SCORM {report['scorm_version'] or 'unknown'}")
    rows=iter(report["activities"])
    activity=next(rows,None)
    for org in report["organizations"]:
        mark="  [default]" if org["id"]==report["default_organization"] else ""
        print(f"\n{org['title']} [{org['id']}]{mark}")
        while activity and activity["organization"]==org["id"]:
            a=activity
            indent="  "*len(a["trail"])
            print(f"{indent}{a['title']} [{a['item']}]  {a['status']}  {a['kind']}")
            if a["resource"] is not None:
                print(f"{indent}  {a['launch'] or '(no launch)'}  |  resources: {', '.join(a['closure'])}")
            if "blocked_by" in a:
                reason = a["blocked_by"]
                diagnostic = report["diagnostics"][reason["diagnostic_index"]]
                route = " -> ".join(reason["resource_path"]) or "(no matching resource)"
                print(f"{indent}  blocked by: {route}  |  {diagnostic['where']}  |  {diagnostic['message']}")
            activity=next(rows,None)
    for d in report["diagnostics"]:
        print(f"[{d['severity']}] {d['where']} · {d['code']} · {d['message']}")
    s=report["summary"]
    print(f"\n{s['activities']} activities · {s['resources']} resources · {s['errors']} errors")


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",help="SCORM ZIP or PIF")
    parser.add_argument("--format",choices=("text","json","csv"),default="text")
    args=parser.parse_args(argv)
    report=inspect(args.package)
    if args.format=="json":
        print(json.dumps(report,indent=2,ensure_ascii=False))
    elif args.format=="csv":
        out=csv.writer(sys.stdout,lineterminator="\n")
        out.writerow(("organization","trail_json","item","title","status","kind","resource","launch","closure_json","blocked_by_json"))
        for a in report["activities"]:
            witness = a.get("blocked_by")
            csv_reason = ""
            if witness:
                diagnostic = report["diagnostics"][witness["diagnostic_index"]]
                csv_reason = json.dumps({"resource_path": witness["resource_path"], **diagnostic}, ensure_ascii=False)
            out.writerow((a["organization"],json.dumps(a["trail"],ensure_ascii=False),a["item"],a["title"],
                          a["status"],a["kind"],a["resource"],a["launch"],json.dumps(a["closure"],ensure_ascii=False),
                          csv_reason))
        for d in report["diagnostics"]:
            print(f"{d['code']} {d['where']}: {d['message']}",file=sys.stderr)
    else:
        display_text(report)
    if any(d["code"]=="unreadable_package" for d in report["diagnostics"]):
        return 2
    return int(report["summary"]["errors"]>0)


if __name__=="__main__":
    raise SystemExit(main())
