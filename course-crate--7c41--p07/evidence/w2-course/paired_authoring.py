"""Independent release-reader check with multiple interacting activities per ZIP."""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo

parser = argparse.ArgumentParser()
parser.add_argument("project", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
src, out = args.project.resolve(), args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
BASE = "{http://www.w3.org/XML/1998/namespace}base"
DEST = "course/lessons/chapter/start.html"
DECK = "course/lessons/slides.html"
EXT = "https://learning.example.org/reader/guide.html"
PUBLIC = "https://media.example.org/handout.pdf"
P = "course/media/credit.txt"
CP12 = "http://www.imsproject.org/xsd/imscp_rootv1p1p2"
CP04 = "http://www.imsglobal.org/xsd/imscp_v1p1"
ADL12 = "http://www.adlnet.org/xsd/adlcp_rootv1p2"
ADL04 = "http://www.adlnet.org/xsd/adlcp_v1p3"

# Each row has hard-coded expectations. Entry order is the manifest's activity order.
# The differing columns give the 2004 literal URI and the 1.2 compatibility URI.
ROWS = [
    ("review", "chapter", "#other", "ready", DEST+"?#red", DEST+"?#red"),
    ("reader", "chapter", "?lang=zh#note", "ready", DEST+"?#red&lang=zh#note", DEST+"?&lang=zh#red"),
    ("unmodified", "chapter", None, "ready", DEST+"?#red", DEST+"?#red"),
    ("item-slides", "slides", "mode=print", "ready", DECK+"?#part?two&mode=print", DECK+"?&mode=print#part?two"),
    ("item-guide", "guide", "?lang=de", "external", EXT+"?edition=teacher#unit?view&lang=de", EXT+"?edition=teacher&lang=de#unit?view"),
    ("guide-dash", "guide-new", "#glossary", "external", EXT+"?#glossary", EXT+"?#glossary"),
    ("item-handout", "handout", "#page2", "external_dependency", "course/lessons/handout.html#page2", "course/lessons/handout.html#page2"),
]
expected_uri = {"chapter": DEST+"?#red", "slides": DECK+"?#part?two", "guide": EXT+"?edition=teacher#unit?view",
                "guide-new": EXT+"?", "handout": "course/lessons/handout.html"}

def package(version, profile, target):
    ns, adl, type_name = (CP12, ADL12, "scormtype") if profile == "1.2" else (CP04, ADL04, "scormType")
    def tag(local):
        return "{"+ns+"}"+local
    ET.register_namespace("", ns)
    ET.register_namespace("adlcp", adl)
    root = ET.Element(tag("manifest"), {"identifier":"authoring",BASE:"course/"})
    metadata = ET.SubElement(root, tag("metadata"))
    ET.SubElement(metadata, tag("schema")).text = "ADL SCORM"
    if version:
        ET.SubElement(metadata,tag("schemaversion")).text = version
    organizations = ET.SubElement(root, tag("organizations"), default="org")
    org = ET.SubElement(organizations,tag("organization"), identifier="org")
    ET.SubElement(org, tag("title")).text = "Field guide"
    for ident, ref, params, *_ in ROWS:
        item = ET.SubElement(org, tag("item"), identifier=ident, identifierref=ref)
        if params is not None:
            item.set("parameters", params)
        ET.SubElement(item,tag("title")).text = ident
    resources = ET.SubElement(root,tag("resources"),{BASE:"lessons/"})
    def resource(ident, base, href, kind, files=(), deps=()):
        attrs={"identifier":ident,"type":"webcontent","{"+adl+"}"+type_name:kind}
        if base is not None: attrs[BASE]=base
        if href is not None: attrs["href"]=href
        node = ET.SubElement(resources, tag("resource"), attrs)
        for f in files: ET.SubElement(node,tag("file"),href=f)
        for dep in deps: ET.SubElement(node,tag("dependency"),identifierref=dep)
    # File bases deliberately include query flags. Both missing and present query
    # delimiters are used on references to the same underlying ZIP member.
    resource("chapter","chapter/start.html?edition=teacher","?#red","sco",["?"],["shared"])
    resource("slides","slides.html?","#part?two","sco",["#outline"],["shared"])
    resource("guide",EXT+"?edition=teacher","#unit?view","asset")
    resource("guide-new",EXT+"?edition=teacher","?","asset")
    resource("handout",None,"handout.html","sco",["handout.html"],["shared","external-asset"])
    resource("shared","../media/credit.txt?",None,"asset",["#credit"])
    resource("external-asset",None,None,"asset",[PUBLIC+"?"])
    files={"imsmanifest.xml": ET.tostring(root,encoding="utf-8",xml_declaration=True),
           DEST:b'<section id="red">Read</section>',DECK:b'<section id="part?two">Slides</section>',
           "course/lessons/handout.html":b'<section id="page2">Handout</section>',P:b"Credit"}
    with ZipFile(target,"w") as archive:
        for name,b in files.items(): archive.writestr(ZipInfo(name,(2026,1,1,0,0,0)),b)

def inspect(name, version, profile):
    work = out/name
    work.mkdir(exist_ok=True)
    archive = work/"course.zip"
    package(version,profile,archive)
    contents = {}
    exits = {}
    for fmt in ("json","csv","text"):
        proc=subprocess.run([sys.executable,"-B",str(src/"course_crate.py"),str(archive),"--format",fmt],
                            capture_output=True,text=True)
        exits[fmt]=proc.returncode
        assert proc.returncode == 0, (name,fmt,proc.stderr)
        (work/("report."+fmt)).write_text(proc.stdout)
        if proc.stderr: (work/(fmt+".stderr")).write_text(proc.stderr)
        contents[fmt]=proc.stdout
    report=json.loads(contents["json"])
    activities=report["activities"]
    assert [a["item"] for a in activities]==[r[0] for r in ROWS]
    tab=list(csv.DictReader(io.StringIO(contents["csv"])))
    assert [r["item"] for r in tab]==[r[0] for r in ROWS]
    lines=contents["text"].splitlines()
    res=report["resources"]
    observations = []
    for i,(ident,rid,params,status,literal,compat) in enumerate(ROWS):
        expected=compat if profile=="1.2" else literal
        offset=next(j for j,s in enumerate(lines) if f"[{ident}]" in s)
        actual={"text":lines[offset+1].strip().split("  |  ")[0],"json":activities[i]["launch"],"csv":tab[i]["launch"]}
        assert all(u==expected for u in actual.values()),(profile,ident,expected,actual)
        assert activities[i]["status"]==tab[i]["status"]==status and activities[i].get("parameters")==params
        observations.append({"id":ident,"expected":expected,"three_format_match":True,"status":status})
    assert res["shared"]["referrers"]==["org/review","org/reader","org/unmodified","org/item-slides","org/item-handout"]
    assert res["shared"]["files"][0]["uri"]==P+"?#credit"
    assert res["shared"]["files"][0]["path"]==P
    assert res["chapter"]["files"][0]["uri"]==DEST+"?"
    assert res["chapter"]["files"][0]["path"]==DEST
    assert res["slides"]["files"][0]["uri"]==DECK+"?#outline"
    assert res["external-asset"]["files"][0]["uri"]==PUBLIC+"?"
    assert res["external-asset"]["files"][0]["path"] is None
    for rid,uri in expected_uri.items(): assert res[rid]["launch"]["uri"]==uri
    assert activities[-1]["closure"]==["handout","shared","external-asset"]
    assert [(d["code"],d["severity"]) for d in report["diagnostics"]]==[("external_dependency","warning")]
    return {"profile":profile,"metadata_version":version,"package_sha256":sha256(archive.read_bytes()).hexdigest(),
            "exits":exits,"activities":observations,"shared_referrers":res["shared"]["referrers"],
            "shared_asset_uri":res["shared"]["files"][0]["uri"],"resources":len(res)}

cases=[("2004","2004 4th Edition","2004"),("1.2","1.2","1.2"),
       ("2004-without-version",None,"2004"),("1.2-without-version",None,"1.2")]
results={name:inspect(name,version,profile) for name,version,profile in cases}
print(json.dumps(results,indent=2))
