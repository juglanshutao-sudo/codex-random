"""Train and audit a personal gesture vocabulary on local traces."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

from recognizer import MODEL_TYPE, POINTS, fingerprint, name, normalize, path_points, recognize, train

APP_ID = 0x47464F4C


def read_json(path):
    if path == "-":
        return json.load(sys.stdin)
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def open_db(path, create=False):
    if not create and not Path(path).is_file():
        raise ValueError(f"folio not found: {path}")
    db = sqlite3.connect(path, timeout=15)
    db.row_factory = sqlite3.Row
    try:
        db.execute("BEGIN IMMEDIATE" if create else "BEGIN")
        tag = db.execute("PRAGMA application_id").fetchone()[0]
        if tag != APP_ID:
            if not create or tag or db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
                raise ValueError("not a Gesture Folio database")
            db.execute("CREATE TABLE samples (id TEXT PRIMARY KEY, label TEXT NOT NULL, writer TEXT, points TEXT NOT NULL)")
            db.execute("""CREATE TABLE events (id INTEGER PRIMARY KEY, model TEXT NOT NULL,
                       writer TEXT, points TEXT NOT NULL, result TEXT NOT NULL, decision TEXT NOT NULL,
                       resolution TEXT, new_label TEXT)""")
            db.execute(f"PRAGMA application_id = {APP_ID}")
            db.execute("PRAGMA user_version = 1")
        if db.execute("PRAGMA user_version").fetchone()[0] != 1:
            raise ValueError("unsupported folio database version")
        db.commit()
    except BaseException:
        db.close()
        raise
    return db


def import_rows(db, rows):
    if not isinstance(rows,list) or not rows:
        raise ValueError("import expects a nonempty JSON array of labeled samples")
    inserted = 0
    with db:
        db.execute("BEGIN IMMEDIATE")
        for item in rows:
            if not isinstance(item,dict):
                raise ValueError("each sample needs id, label and points")
            key = name(item.get("id"),"id")
            if key.startswith("review/"):
                raise ValueError("sample IDs beginning with review/ are reserved")
            label = name(item.get("label"),"label")
            writer = item.get("writer")
            if writer is not None:
                name(writer,"writer")
            raw = item.get("points")
            path_points(raw)  # Validate geometry while retaining every recorded sample.
            points = encode([[float(x), float(y)] for x, y in raw])
            prev = db.execute("SELECT label,writer,points FROM samples WHERE id=?",(key,)).fetchone()
            if prev:
                if tuple(prev) != (label,writer,points):
                    raise ValueError(f"conflicting sample ID {key!r}; batch rolled back")
            else:
                db.execute("INSERT INTO samples VALUES (?,?,?,?)",(key,label,writer,points))
                inserted += 1
    return {"inserted":inserted,"unchanged":len(rows)-inserted}


def load_model(path):
    obj = read_json(path)
    try:
        m = obj["model"]
        if m["format"] != MODEL_TYPE or obj["sha256"] != fingerprint(m):
            raise ValueError("unsupported model format or fingerprint mismatch")
        if not isinstance(m["classes"],dict) or len(m["classes"]) < 2:
            raise ValueError("model needs at least two classes")
        def scaled(value,upper):
            return type(value) in (float,int) and 0 < value <= upper
        if not scaled(m["min_margin"],1):
            raise ValueError("invalid margin")
        for label,c in m["classes"].items():
            name(label,"label")
            if not scaled(c["limit"],1) or not isinstance(c["templates"],list) or not c["templates"]:
                raise ValueError("invalid class or templates")
            for t in c["templates"]:
                name(t["source"],"template ID")
                path = t["path"]
                if len(path) != POINTS or any(len(p)!=2 or any(type(v) not in (int,float) or not -2<=v<=2 for v in p) for p in path):
                    raise ValueError("invalid template coordinates")
        return m,obj["sha256"]
    except (AttributeError,IndexError,KeyError,TypeError) as exc:
        raise ValueError("malformed Gesture Folio model") from exc


def save_model(model,path):
    dest = Path(path)
    if dest.exists():
        load_model(path)  # Only replace a recognizable model.
    digest = fingerprint(model)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=dest.parent,delete=False) as out:
            temp = Path(out.name)
            out.write(encode({"model":model,"sha256":digest})+"\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp,dest)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return digest


def event(db,key):
    if not 1 <= key <= 2**63 - 1:
        raise ValueError("event ID must be a positive signed 64-bit integer")
    row = db.execute("SELECT * FROM events WHERE id=?",(key,)).fetchone()
    if row is None:
        raise ValueError(f"event {key} does not exist")
    return row


def resolve(db,key,label,unknown):
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = event(db,key)
        action = "unknown" if unknown else "labeled"
        if row["resolution"]:
            if (row["resolution"],row["new_label"]) == (action,label):
                return {"event":key,"resolution":action,"changed":False}
            raise ValueError("event already resolved differently")
        if label is not None:
            name(label,"label")
            db.execute("INSERT INTO samples VALUES (?,?,?,?)",
                       (f"review/{key}",label,row["writer"],row["points"]))
        db.execute("UPDATE events SET resolution=?,new_label=? WHERE id=?",(action,label,key))
    return {"event":key,"resolution":action,"label":label,"changed":True}


def sketch(raw):
    # Terminal cells are taller than wide. Recenter without distorting aspect.
    path = normalize(raw)
    cx = (min(x for x,y in path)+max(x for x,y in path))/2
    cy = (min(y for x,y in path)+max(y for x,y in path))/2
    cells = [(round(13+(x-cx)*24),round(7+(y-cy)*12)) for x,y in path]
    grid = [[" "]*27 for _ in range(15)]
    for (x,y),(u,v) in zip(cells,cells[1:]):
        n = max(abs(u-x),abs(v-y),1)
        for i in range(n+1):
            grid[round(y+(v-y)*i/n)][round(x+(u-x)*i/n)] = "*"
    for (x,y),marker in ((cells[0],"S"),(cells[-1],"E")):
        grid[y][x] = marker
    if cells[0] == cells[-1]:
        x,y = cells[0]
        grid[y][x] = "@"
    return ["".join(row).rstrip() for row in grid]


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd",required=True)
    for cmd,desc in [
        ("import","add labeled examples from a JSON array, atomically"),
        ("train","learn and save a reloadable model"),
        ("predict","rank a stroke and optionally record it in a folio"),
        ("review","list unresolved uncertain strokes"),
        ("inspect","show an event's original path, evidence and model identity"),
        ("resolve","label a stroke for retraining, or mark it unknown")]:
        child = sub.add_parser(cmd,help=desc)
        if cmd != "predict":
            child.add_argument("db",help="local SQLite folio")
        if cmd == "import":
            child.add_argument("samples",help="JSON file or - for standard input")
        if cmd in ("train","predict"):
            child.add_argument("model",help="model JSON path")
        if cmd == "predict":
            child.add_argument("stroke",help="ordered JSON point array, or - for stdin")
            child.add_argument("--log",metavar="DB",help="record decision and source path in an existing folio")
            child.add_argument("--writer",help="writer of the logged stroke")
        if cmd == "review":
            child.add_argument("--all",action="store_true",help="include accepted and resolved events")
        if cmd in ("inspect","resolve"):
            child.add_argument("event",type=int)
        if cmd == "resolve":
            choice = child.add_mutually_exclusive_group(required=True)
            choice.add_argument("--label")
            choice.add_argument("--unknown",action="store_true")
    return p


def run(a):
    if a.cmd == "predict":
        m,digest = load_model(a.model)
        raw = read_json(a.stroke)
        r = recognize(m,raw)
        r["model_sha256"] = digest
        if a.writer is not None:
            name(a.writer,"writer")
            if not a.log:
                raise ValueError("--writer needs --log DB")
        if a.log:
            with closing(open_db(a.log)) as db, db:
                ev = db.execute("INSERT INTO events (model,writer,points,result,decision) VALUES (?,?,?,?,?)",
                                (digest,a.writer,encode(raw),encode(r),r["decision"]))
                r["event"] = ev.lastrowid
        return r
    with closing(open_db(a.db,a.cmd == "import")) as db:
        if a.cmd == "import":
            return import_rows(db,read_json(a.samples))
        if a.cmd == "train":
            rows = [dict(r) for r in db.execute("SELECT * FROM samples ORDER BY id")]
            for r in rows:
                r["points"] = json.loads(r["points"])
            model = train(rows)
            digest = save_model(model,a.model)
            return {"model_sha256":digest,"samples":len(rows),"labels":list(model["classes"])}
        if a.cmd == "review":
            query = "SELECT * FROM events"
            if not a.all:
                query += " WHERE decision='review' AND resolution IS NULL"
            return [{"event":r["id"],"decision":r["decision"],"nearest":json.loads(r["result"])["ranking"][0]["label"],
                     "resolution":r["resolution"],"label":r["new_label"]} for r in db.execute(query+" ORDER BY id")]
        if a.cmd == "inspect":
            r = event(db,a.event)
            raw = json.loads(r["points"])
            return {"event":r["id"],"writer":r["writer"],"points":raw,"sketch":sketch(raw),
                    "result":json.loads(r["result"]),"resolution":r["resolution"],"label":r["new_label"]}
        return resolve(db,a.event,a.label,a.unknown)


if __name__ == "__main__":
    try:
        args = parser().parse_args()
        result = run(args)
        if args.cmd == "inspect":
            print("S=start E=end @=closed",file=sys.stderr)
            print("\n".join(result.pop("sketch")),file=sys.stderr)
        print(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2))
    except (ValueError,OSError,sqlite3.Error) as exc:
        print(f"folio: {exc}",file=sys.stderr)
        sys.exit(2)
