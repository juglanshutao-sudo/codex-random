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
    notes = case.get("notes",{})
    require(isinstance(notes,dict) and set(notes) <= set(case["choices"]) and
            all(isinstance(v,str) and v.strip() for v in notes.values()), "invalid decision notes")
    return docs, graph, report


def publication_record(case, report, raw):
    record = {**report, "inputs":{s:case["inputs"][s]["sha256"] for s in SIDES},
              "choices":case["choices"], "output_sha256":digest(raw)}
    if case.get("notes"):
        record["decision_notes"] = case["notes"]
    return record


def audit(path):
    case = json.loads((path/"case.json").read_text(encoding="utf8"))
    docs, graph, report = evaluate(case)
    require(not report["conflicts"], "archived case contains unresolved conflicts")
    actual = (path/"merged.eaf").read_bytes()
    require(actual == docs[0].render(graph), "EAF differs from replay of the archived inputs and choices")
    require(Document(actual).graph == graph, "reopened graph differs")
    want = publication_record(case, report, actual)
    require(json.loads((path/"provenance.json").read_text(encoding="utf8")) == want,
            "provenance differs from replay of the archived inputs and choices")
    return dict(status="verified",output_sha256=digest(actual),entities=len(graph),
                decisions=len(case["choices"]),renames=len(report["B_id_map"]))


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
    cmd.add_argument("--note",help="editor rationale preserved with the decision")
    cmd.add_argument("-o",type=Path,required=True)
    cmd = sub.add_parser("export",help="publish validated EAF plus provenance in a new directory")
    cmd.add_argument("case",type=Path)
    cmd.add_argument("-o",type=Path,required=True)
    cmd = sub.add_parser("inspect",help="read an EAF and validate its graph")
    cmd.add_argument("file",type=Path)
    cmd = sub.add_parser("trace",help="trace a final entity to its three inputs and affected descendants")
    cmd.add_argument("case",type=Path)
    cmd.add_argument("key",help="an output entity key, e.g. ann/a5_B or slot/ts2")
    cmd = sub.add_parser("audit",help="replay a publication directory and compare EAF plus provenance")
    cmd.add_argument("publication",type=Path)
    a = parser.parse_args(args)
    if a.cmd=="audit":
        print(dumps(audit(a.publication)),end="")
        return 0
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
        if a.cmd=="trace":
            from handoff import trace
            print(dumps(trace(a.key,docs,graph,report,case.get("notes",{}))),end="")
            return 0
        if a.cmd=="choose":
            require(a.id in {c["id"] for c in report["conflicts"]},"unknown or already resolved conflict ID")
            case["choices"][a.id] = a.side
            if a.note is not None:
                require(a.note.strip(), "empty decision note")
                case.setdefault("notes",{})[a.id] = a.note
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
                create(stage/"provenance.json",publication_record(case,report,raw))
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
