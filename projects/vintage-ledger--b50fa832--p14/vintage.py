#!/usr/bin/env python3
"""Vintage Ledger CLI. Run python3 vintage.py --help."""
import argparse
from contextlib import closing
import csv
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

import ledger as L

def json_bytes(data):
    return (json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()

def export(db, target, query):
    summary, files = L.report(db, **query)
    return write_bundle(db, target, "VintageLedger/1", ("old", "new", "start", "end", "revision"), summary, files)

def export_trace(db, target, query):
    summary, files = L.trace(db, **query)
    return write_bundle(db, target, "VintageLedger/Trace1", ("key", "period", "cutoff", "revision"), summary, files)

def write_bundle(db, target, bundle_format, query_fields, summary, files):
    editions = []
    for row in db.execute("select * from edition where seq<=? order by seq", (summary["revision"],)):
        meta = dict(row)
        name = f"sources/{meta['seq']:08d}.csv"
        files[name] = meta.pop("body")
        meta["member"] = name
        editions.append(meta)
    files["summary.json"] = json_bytes(summary)
    manifest = {"format": bundle_format, "config": L.config(db), "editions": editions,
                "query": {k: summary[k] for k in query_fields},
                "sha256": {k:L.digest(v) for k,v in files.items()}}
    # Publish the complete ZIP on the same filesystem without clobbering existing files.
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".vintage-", delete=False) as temp:
        tmp = Path(temp.name)
    try:
        with ZipFile(tmp, "w", ZIP_DEFLATED) as z:
            z.writestr("manifest.json", json_bytes(manifest))
            for name, data in files.items():
                z.writestr(name, data)
        os.link(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)
    return summary

def verify(path):
    with ZipFile(path) as z, tempfile.TemporaryDirectory() as tmp:
        names = z.namelist()
        if len(names) != len(set(names)):
            raise L.Invalid("duplicate archive member")
        m = json.loads(z.read("manifest.json"))
        if m["format"] == "VintageLedger/1":
            expected = {"before.csv", "after.csv", "contributions.csv", "summary.json"}
            replay = L.report
        elif m["format"] == "VintageLedger/Trace1":
            expected = {"publications.csv", "imports.csv", "summary.json"}
            replay = L.trace
        else:
            raise L.Invalid("unsupported bundle")
        expected.update(f"sources/{i:08d}.csv" for i in range(1, 1+len(m["editions"])))
        if set(names) != expected | {"manifest.json"} or set(m["sha256"]) != expected:
            raise L.Invalid("archive inventory mismatch")
        for k in expected:
            if L.digest(z.read(k)) != m["sha256"][k]:
                raise L.Invalid(f"hash mismatch: {k}")
        dbpath = Path(tmp) / "replay.db"
        L.initialize(dbpath, **m["config"])
        with closing(L.connect(dbpath)) as db:
            for i, ed in enumerate(m["editions"], 1):
                member = f"sources/{i:08d}.csv"
                if (type(ed["seq"]) is not int
                        or ed["previous"] is not None and type(ed["previous"]) is not int
                        or (ed["seq"], ed["member"], ed["sha"]) != (i, member, m["sha256"][member])):
                    raise L.Invalid(f"invalid edition metadata at {i}")
                seq, status = L.ingest(db, ed["vintage"], ed["mode"], ed["name"], z.read(member),
                                       ed["previous"], loaded=ed["loaded"])
                if (seq, status) != (i, "imported"):
                    raise L.Invalid(f"invalid edition chain at {i}")
            if type(m["query"]["revision"]) is not int or m["query"]["revision"] != len(m["editions"]):
                raise L.Invalid("bundle revision does not match history")
            summary, files = replay(db, **m["query"])
        files["summary.json"] = json_bytes(summary)
        for name, data in files.items():
            if data != z.read(name):
                raise L.Invalid(f"replay disagrees: {name}")
        return summary

def parser():
    p = argparse.ArgumentParser(description="Replay source vintages and reconcile exact report revisions.")
    sub = p.add_subparsers(dest="cmd", required=True)
    init = sub.add_parser("init", help="create a new ledger")
    init.add_argument("db", type=Path)
    init.add_argument("--unit", required=True)
    init.add_argument("--scale", type=int, required=True)
    init.add_argument("--releases", choices=L.FORMATS, required=True)
    init.add_argument("--periods", choices=L.FORMATS, required=True)
    imp = sub.add_parser("import", help="atomically record one release")
    imp.add_argument("db", type=Path)
    imp.add_argument("vintage")
    imp.add_argument("mode", choices=("full", "patch"))
    imp.add_argument("csv", type=Path)
    imp.add_argument("--replace", type=int, metavar="REV", help="supersede this same-vintage revision")
    history = sub.add_parser("releases", help="print the import chain and SHA-256 hashes")
    history.add_argument("db", type=Path)
    snap = sub.add_parser("snapshot", help="write an as-of CSV to stdout")
    rep = sub.add_parser("report", help="write a self-contained report ZIP and print totals")
    for s in [snap, rep]:
        s.add_argument("db", type=Path)
        if s is snap:
            s.add_argument("cutoff")
        else:
            s.add_argument("old")
            s.add_argument("new")
        s.add_argument("start", help="inclusive first observation period")
        s.add_argument("end", help="inclusive last observation period")
        s.add_argument("--revision", type=int, help="pin the local import sequence")
    rep.add_argument("output", type=Path)
    trace = sub.add_parser("trace", help="audit an observation across publications and local imports")
    trace.add_argument("db", type=Path)
    trace.add_argument("key")
    trace.add_argument("period")
    trace.add_argument("cutoff", help="inclusive publication cutoff")
    trace.add_argument("output", type=Path)
    trace.add_argument("--revision", type=int, help="pin the local import sequence")
    check = sub.add_parser("verify", help="rebuild an export in a fresh temporary ledger")
    check.add_argument("zip", type=Path)
    return p

def main(args=None):
    a = parser().parse_args(args)
    if a.cmd == "init":
        L.initialize(a.db, a.unit, a.scale, a.releases, a.periods)
        return
    if a.cmd == "verify":
        summary = verify(a.zip)
        if "difference" in summary:
            result = f"difference {summary['difference']}"
        else:
            result = f"{summary['publications']} publications and {summary['imports']} imports"
        print(f"Verified hashes and replayed revision {summary['revision']}; {result}")
        return
    with closing(L.connect(a.db)) as db:
        if a.cmd == "import":
            rev, action = L.ingest(db, a.vintage, a.mode, a.csv.name, a.csv.read_bytes(), a.replace)
            print(f"{action} revision {rev}")
        elif a.cmd == "releases":
            rows = db.execute("select seq,vintage,mode,name,sha,loaded,previous from edition order by seq")
            print(json_bytes([dict(r) for r in rows]).decode(), end="")
        elif a.cmd == "snapshot":
            db.execute("begin")
            state = L.snapshot(db, a.cutoff, a.start, a.end, a.revision)
            sys.stdout.buffer.write(L.snapshot_bytes(state, L.config(db)["scale"]))
        elif a.cmd == "trace":
            db.execute("begin")
            query = {k: getattr(a, k) for k in ("key", "period", "cutoff", "revision")}
            print(json_bytes(export_trace(db, a.output, query)).decode(), end="")
        else:
            db.execute("begin")
            query = {k:getattr(a,k) for k in ("old","new","start","end","revision")}
            print(json_bytes(export(db, a.output, query)).decode(), end="")

if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error, csv.Error, BadZipFile) as exc:
        sys.exit(f"vintage: {exc}")
