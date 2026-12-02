"""A local, replayable ELAN review desk. Python 3.9+."""
import argparse
import base64
import binascii
import hashlib
import json
from pathlib import Path
import tempfile
import sys
from xml.etree.ElementTree import ParseError

from eaf_graph import Document, Invalid, require
from merge import SIDES, merge


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2)+"\n"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def create(path, data):
    with path.open("x", encoding="utf-8") as out:
        out.write(dumps(data))


def unpack(case):
    require(isinstance(case,dict) and case.get("format")=="tier-accord/1","unsupported case format")
    docs = []
    for s in SIDES:
        src = case["inputs"][s]
        raw = base64.b64decode(src["xml_base64"],validate=True)
        require(digest(raw)==src["sha256"],"source checksum mismatch: "+s)
        docs.append(Document(raw))
    return docs


def evaluate(case):
    docs = unpack(case)
    graph, report = merge(docs,case["choices"])
    return docs, graph, report


def main(args=None):
    parser = argparse.ArgumentParser(description="双人语料合稿台 · Three-way ELAN review")
    sub = parser.add_subparsers(dest="cmd",required=True)
    cmd = sub.add_parser("start",help="create self-contained case from base/A/B EAF")
    for s in SIDES: cmd.add_argument(s,type=Path)
    cmd.add_argument("-o",type=Path,required=True)
    cmd = sub.add_parser("review",help="show unresolved fields or next structural witness")
    cmd.add_argument("case",type=Path)
    cmd = sub.add_parser("choose",help="save a conflict decision in a fresh case file")
    cmd.add_argument("case",type=Path)
    cmd.add_argument("id")
    cmd.add_argument("side",choices=SIDES)
    cmd.add_argument("-o",type=Path,required=True)
    cmd = sub.add_parser("export",help="publish validated EAF plus provenance in a new directory")
    cmd.add_argument("case",type=Path)
    cmd.add_argument("-o",type=Path,required=True)
    cmd = sub.add_parser("inspect",help="read an EAF and validate its graph")
    cmd.add_argument("file",type=Path)
    a = parser.parse_args(args)
    if a.cmd=="inspect":
        d = Document(a.file.read_bytes())
        print(dumps({"tiers":d.tiers,"entities":d.graph}),end="")
        return 0
    if a.cmd=="start":
        inputs = {}
        for s in SIDES:
            src = getattr(a,s)
            raw = src.read_bytes()
            inputs[s] = {"filename":src.name,"sha256":digest(raw),"xml_base64":base64.b64encode(raw).decode("ascii")}
        case = {"format":"tier-accord/1","inputs":inputs,"choices":{}}
        docs,graph,report = evaluate(case)
        create(a.o,case)
    else:
        case = json.loads(a.case.read_text(encoding="utf-8"))
        docs,graph,report = evaluate(case)
        if a.cmd=="choose":
            require(a.id in {c["id"] for c in report["conflicts"]},"unknown or already resolved conflict ID")
            case["choices"][a.id] = a.side
            docs,graph,report = evaluate(case)
            create(a.o,case)
        if a.cmd=="export":
            require(not report["conflicts"], "export blocked: open conflict " + str([c["id"] for c in report["conflicts"]]))
            require(not a.o.exists(), "output directory already exists")
            raw = docs[0].render(graph)
            require(Document(raw).graph==graph, "round-trip graph differs")
            with tempfile.TemporaryDirectory(dir=a.o.parent) as tmp:
                stage = Path(tmp)/"publication"
                stage.mkdir()
                (stage/"merged.eaf").write_bytes(raw)
                create(stage/"case.json",case)
                create(stage/"provenance.json",{**report,"inputs":{s:case["inputs"][s]["sha256"] for s in SIDES},
                                                "choices":case["choices"],"output_sha256":digest(raw)})
                stage.rename(a.o)
            print("Exported",a.o/"merged.eaf")
            return 0
    print(dumps({"status":"review" if report["conflicts"] else "ready","conflicts":report["conflicts"],
                 "B_id_map":report["B_id_map"]}),end="")
    return 0

if __name__=="__main__":
    try: sys.exit(main())
    except (Invalid,OSError,ValueError,ParseError,KeyError,TypeError,binascii.Error) as err:
        print("tier-accord:",err,file=sys.stderr)
        sys.exit(2)
