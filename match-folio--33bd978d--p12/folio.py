"""Match Folio • reconcile two small, one-to-one workshop registers offline."""
import argparse
from collections import Counter
from contextlib import closing
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from uuid import uuid4

from linkage import FIELDS, LEVELS, assign, fit, ledger, parse_csv, score

EDIT = ("decision", "note")
REVIEW = ("case_id","revision","left_id","right_id",*EDIT,"suggested","conflict",
          "model_probability","log2_odds","prior_bits", "left_source","right_source",
          *(item for f in FIELDS for item in (f"left_{f}",f"right_{f}",f"{f}_level",f"{f}_bits")))


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+"\n"


def csv_out(path, header, rows):
    with Path(path).open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, header, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def new_file(dest, writer):
    """Publish complete output with no overwrite, including simultaneous creators."""
    dest = Path(dest)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path = Path(tmp)/"work"
        writer(path)
        os.link(path, dest)


def validate_model(model):
    try:
        if model["format"] != "folio-model/1":
            raise ValueError("unrecognized model format")
        for f in FIELDS:
            values = model["parameters"][f]
            for k in LEVELS[f]:
                m, u, bits = (values[k][p] for p in ("m","u","bits"))
                if not (0 < m <= 1 and 0 < u <= 1 and math.isclose(bits, math.log2(m/u), abs_tol=1e-12)):
                    raise ValueError(f"invalid model probabilities in {f}/{k}")
            for p in ("m","u"):
                if not math.isclose(sum(values[k][p] for k in LEVELS[f]), 1):
                    raise ValueError(f"invalid model normalization in {f}")
    except (TypeError, KeyError, OverflowError) as exc:
        raise ValueError("malformed model parameters") from exc


def initialize(modelpath, leftpath, rightpath, destination, threshold, floor, overlap):
    if not (0 <= floor <= threshold < 1 and threshold > 0 and 0 < overlap < 1):
        raise ValueError("require 0 <= floor <= threshold < 1, threshold > 0 and 0 < overlap < 1")
    raw = Path(modelpath).read_bytes()
    model = json.loads(raw)
    validate_model(model)
    left, lh = ledger(leftpath)
    right, rh = ledger(rightpath)
    if max(len(left),len(right)) > 250:
        raise ValueError("small-register limit: at most 250 records per side")
    meta = {"format":"match-folio/1","case_id":uuid4().hex, "revision":0,
            "sha256":{"model":hashlib.sha256(raw).hexdigest(),"left":lh,"right":rh},
            "input_names":{"model":Path(modelpath).name,"left":Path(leftpath).name,"right":Path(rightpath).name},
            "threshold":threshold, "floor":floor, "overlap":overlap,
            "prior":overlap/max(len(left),len(right)), "model":model, "left":left, "right":right}
    def create(path):
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""
                CREATE TABLE info(payload TEXT NOT NULL);
                CREATE TABLE decisions(l TEXT,r TEXT,state TEXT,note TEXT, PRIMARY KEY(l,r));
                CREATE TABLE history(revision INTEGER, stamp TEXT, editor TEXT, l TEXT, r TEXT,
                                     before_state TEXT, after_state TEXT, before_note TEXT, after_note TEXT);
            """)
            db.execute("INSERT INTO info VALUES (?)",(dump(meta),))
    new_file(destination,create)


def connect(path):
    db = sqlite3.connect(Path(path).resolve().as_uri()+"?mode=rw", uri=True)
    db.row_factory = sqlite3.Row
    return db


def context(db):
    meta = json.loads(db.execute("SELECT payload FROM info").fetchone()[0])
    decisions = {(r["l"],r["r"]):(r["state"],r["note"]) for r in db.execute("SELECT * FROM decisions")}
    return meta, decisions


def assignment_inputs(meta, decisions):
    left, right = meta["left"], meta["right"]
    ls, rs = sorted(left), sorted(right)
    accepted = {k for k,v in decisions.items() if v[0]=="accept"}
    locked_l, locked_r = {l for l,r in accepted}, {r for l,r in accepted}
    lc, rc = Counter(), Counter()
    details, matrix, shown = {}, [], set(decisions)
    for l in ls:
        weights = []
        for r in rs:
            p, lv, bits, logodds = score(left[l],right[r],meta["model"],meta["prior"])
            details[l,r] = (p, lv, bits, logodds)
            viable = p >= meta["threshold"] and any(level != "missing" for level in lv.values())
            free = decisions.get((l,r),("pending",""))[0] != "reject" and l not in locked_l and r not in locked_r
            if p >= meta["floor"]:
                shown.add((l,r))
            if viable and free:
                lc[l] += 1
                rc[r] += 1
            weights.append(p if viable and free else 0)
        matrix.append(weights)
    return ls, rs, matrix, details, shown, lc, rc


def candidates(meta, decisions):
    left, right = meta["left"], meta["right"]
    ls, rs, matrix, details, shown, lc, rc = assignment_inputs(meta, decisions)
    chosen = {(ls[i],rs[j]) for i,j in assign(matrix)}
    prior_bits = math.log2(meta["prior"]/(1-meta["prior"]))
    for l,r in sorted(shown, key=lambda k:(k[0],-details[k][0],k[1])):
        p, levels, bits, odds = details[l,r]
        state, note = decisions.get((l,r), ("pending",""))
        row = dict(case_id=meta["case_id"],revision=str(meta["revision"]),left_id=l,right_id=r,
                   decision=state,note=note, suggested="yes" if (l,r) in chosen else "no",
                   conflict="yes" if lc[l]>1 or rc[r]>1 else "no",
                   model_probability=f"{p:.9f}",log2_odds=f"{odds:.6f}",prior_bits=f"{prior_bits:.6f}",
                   left_source=left[l]["source"],right_source=right[r]["source"])
        for f in FIELDS:
            row.update({f"left_{f}":left[l][f],f"right_{f}":right[r][f],
                        f"{f}_level":levels[f],f"{f}_bits":f"{bits[f]:.6f}"})
        yield row


def review(case, output):
    with closing(connect(case)) as db, db:
        db.execute("BEGIN")
        rows = list(candidates(*context(db)))
    new_file(output,lambda dest:csv_out(dest, REVIEW,rows))
    return len(rows)


def apply(case, sheet, editor):
    if not editor.strip():
        raise ValueError("editor name required")
    edits, _ = parse_csv(sheet,REVIEW)
    if not edits:
        raise ValueError("empty review sheet")
    with closing(connect(case)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        meta, decisions = context(db)
        lookup = {(row["left_id"],row["right_id"]):row for row in candidates(meta,decisions)}
        changes, seen = [], set()
        for row in edits:
            key = row["left_id"],row["right_id"]
            if row["case_id"] != meta["case_id"] or row["revision"] != str(meta["revision"]):
                raise ValueError("stale or different case: export a fresh review sheet")
            if key in seen or key not in lookup:
                raise ValueError(f"unknown or repeated candidate {key}")
            seen.add(key)
            if any(row[col] != lookup[key][col] for col in REVIEW if col not in EDIT):
                raise ValueError(f"{key}: evidence changed; edit only decision and note")
            state, note = row["decision"],row["note"]
            if state not in ("pending","accept","reject"):
                raise ValueError(f"{key}: decision must be pending, accept or reject")
            before = decisions.get(key,("pending",""))
            if before != (state,note):
                changes.append((*key,*before,state,note))
                decisions[key] = (state,note)
        active = [k for k,v in decisions.items() if v[0]=="accept"]
        if any(len({k[i] for k in active}) < len(active) for i in (0,1)):
            raise ValueError("accepted pairs collide: reopen the former link in this sheet")
        if changes:
            meta["revision"] += 1
            stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
            for l,r,old,oldnote,new,newnote in changes:
                db.execute("INSERT OR REPLACE INTO decisions VALUES (?,?,?,?)",(l,r,new,newnote))
                db.execute("INSERT INTO history VALUES (?,?,?,?,?,?,?,?,?)",
                           (meta["revision"],stamp,editor.strip(),l,r,old,new,oldnote,newnote))
            db.execute("UPDATE info SET payload=?",(dump(meta),))
        return len(changes),meta["revision"]


def export(case, dest):
    dest = Path(dest)
    if dest.exists():
        raise ValueError(f"exists: {dest}; use a new export directory")
    tmp = Path(tempfile.mkdtemp(dir=dest.parent))
    try:
        with closing(connect(case)) as db, db:
            db.execute("BEGIN")
            meta, decisions = context(db)
            hist = [dict(row) for row in db.execute("SELECT * FROM history ORDER BY revision,l,r")]
        rows = list(candidates(meta,decisions))
        accepted = [r for r in rows if r["decision"]=="accept"]
        csv_out(tmp/"links.csv",REVIEW,accepted)
        audit_header = ("revision","stamp","editor","l","r","before_state","after_state","before_note","after_note")
        for row in hist:
            row["left_source"] = meta["left"][row["l"]]["source"]
            row["right_source"] = meta["right"][row["r"]]["source"]
        csv_out(tmp/"history.csv",(*audit_header,"left_source","right_source"),hist)
        unresolved = []
        for side in ("left","right"):
            used = {r[side+"_id"] for r in accepted}
            for k,rec in sorted(meta[side].items()):
                if k not in used:
                    unresolved.append({"side":side,**rec})
        csv_out(tmp/"unlinked.csv",("side","id",*FIELDS,"source"),unresolved)
        (tmp/"manifest.json").write_text(dump({k:v for k,v in meta.items() if k not in ("left","right")}),encoding="utf-8")
        tmp.rename(dest)
        return len(accepted),len(unresolved),len(hist)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command",required=True)
    train = sub.add_parser("train",help="learn field probabilities from labelled pairs")
    for k in ("left","right","labels","model"):
        train.add_argument(k)
    init = sub.add_parser("open",help="create a case with embedded source ledgers and model")
    for k in ("model","left","right","case"):
        init.add_argument(k)
    for k,d in (("threshold",.50),("floor",.02),("overlap",.75)):
        init.add_argument("--"+k,type=float,default=d)
    for verb,help_text in (("review","write a fresh editable review CSV"),
                           ("apply","commit edits from a review CSV"),
                           ("export","write accepted links, audit trail and unlinked inventory")):
        cmd = sub.add_parser(verb,help=help_text)
        cmd.add_argument("case")
        cmd.add_argument("path")
        if verb=="apply":
            cmd.add_argument("--editor",required=True)
    a = p.parse_args()
    try:
        if a.command=="train":
            model = fit(a.left,a.right,a.labels)
            new_file(a.model,lambda dest:dest.write_text(dump(model),encoding="utf-8"))
            print("trained",model["counts"])
        elif a.command=="open":
            initialize(a.model,a.left,a.right,a.case,a.threshold,a.floor,a.overlap)
            print("opened",a.case)
        elif a.command=="review":
            print("review rows",review(a.case,a.path))
        elif a.command=="apply":
            n,rev = apply(a.case,a.path,a.editor)
            print(f"revision {rev}, {n} changes")
        else:
            links,unlinked,history = export(a.case,a.path)
            print(f"exported {links} accepted links, {unlinked} unlinked records, {history} audit events")
    except (ValueError, OSError, csv.Error, sqlite3.Error) as exc:
        p.exit(2, f"match-folio: {exc}\n")


if __name__=="__main__":
    main()
