"""Offline training, interpretable scoring, and revisioned steel fault review."""
import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile, BadZipFile

import numpy as np
import scipy
import sklearn
from scipy.optimize import minimize_scalar
from scipy.special import logsumexp, softmax
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ARCHIVE_SHA = "cb8eb9859198b63f053e443513036b401746fa517ef58bd17c846c6741c93919"
DEFAULT_ARCHIVE = Path(__file__).resolve().parent / "data" / "uci-steel.zip"
LABELS = ["Pastry","Z_Scratch","K_Scatch","Stains","Dirtiness","Bumps","Other_Faults"]
FEATURES = """X_Minimum X_Maximum Y_Minimum Y_Maximum Pixels_Areas X_Perimeter Y_Perimeter
Sum_of_Luminosity Minimum_of_Luminosity Maximum_of_Luminosity Length_of_Conveyer TypeOfSteel_A300
TypeOfSteel_A400 Steel_Plate_Thickness Edges_Index Empty_Index Square_Index Outside_X_Index
Edges_X_Index Edges_Y_Index Outside_Global_Index LogOfAreas Log_X_Index Log_Y_Index
Orientation_Index Luminosity_Index SigmoidOfAreas""".split()
APP_ID = 0x53544C31


def encoded(data):
    return json.dumps(data, sort_keys=True, separators=(",",":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def table(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(fields)
        w.writerows(rows)


def load_archive(path):
    raw = Path(path).read_bytes()
    if digest(raw) != ARCHIVE_SHA:
        raise ValueError("input is not the pinned UCI steel archive")
    with ZipFile(io.BytesIO(raw)) as z:
        names = z.read("Faults27x7_var").decode().splitlines()
        data = np.loadtxt(io.BytesIO(z.read("Faults.NNA")))
    flags = data[:, 27:]
    if names != FEATURES + LABELS or data.shape != (1941,34) or not np.isfinite(data).all():
        raise ValueError("unexpected archive dimensions, feature taxonomy or values")
    if not np.isin(flags,[0,1]).all() or not (flags.sum(axis=1) == 1).all():
        raise ValueError("class taxonomy must be one-hot")
    return data[:, :27], flags.argmax(axis=1)


def partitions(y):
    work, test = train_test_split(np.arange(len(y)), test_size=.2, stratify=y, random_state=1601)
    work, policy = train_test_split(work, test_size=.125, stratify=y[work], random_state=1602)
    train, temp = train_test_split(work, test_size=3/14, stratify=y[work], random_state=1603)
    return dict(train=train, temperature=temp, policy=policy, test=test)


def nll(scores, truth, temp):
    scores = scores / temp
    return float(np.mean(logsumexp(scores,axis=1) - scores[np.arange(len(truth)), truth]))


def gate(probs, outlier, cutoff):
    if cutoff is None:
        return np.zeros(len(probs), dtype=bool)
    return (probs.max(axis=1) >= cutoff) & ~outlier


def select_cutoff(probs, truth, outside):
    # Prespecified policy: maximize supported coverage at >=85% empirical
    # accuracy on a disjoint policy split. Insufficient support defers all rows.
    for cutoff in sorted(set(probs.max(axis=1))):
        keep = gate(probs, outside, cutoff)
        if keep.sum() >= 20 and np.mean(probs[keep].argmax(axis=1) == truth[keep]) >= .85:
            return float(cutoff)
    return None


def metrics(truth, predicted):
    matrix = confusion_matrix(truth,predicted,labels=np.arange(len(LABELS)))
    return {"n":len(truth), "macro_f1":float(f1_score(truth,predicted,average="macro")),
            "accuracy":float(np.mean(truth == predicted)), "confusion":matrix.tolist(),
            "recall":dict(zip(LABELS,(matrix.diagonal()/matrix.sum(axis=1)).tolist()))}


def selection_metrics(truth, probs, outside, cutoff):
    keep = gate(probs, outside, cutoff)
    return dict(accepted=int(keep.sum()), total=len(truth), range_flagged=int(outside.sum()),
                coverage=float(keep.mean()),
                accepted_accuracy=float(np.mean(probs[keep].argmax(axis=1)==truth[keep])) if keep.any() else None)


def train(archive, out):
    out = Path(out)
    if out.exists():
        raise ValueError("training destination must be a new directory")
    x, y = load_archive(archive)
    split = partitions(y)
    fit, temp, policy, test = (split[k] for k in ("train","temperature","policy","test"))
    scaler = StandardScaler().fit(x[fit])
    model = LogisticRegression(max_iter=1000, C=1).fit(scaler.transform(x[fit]),y[fit])
    scores = model.decision_function(scaler.transform(x))
    opt = minimize_scalar(lambda t:nll(scores[temp],y[temp],t),bounds=(.1,10),method="bounded")
    if not opt.success:
        raise ValueError("temperature optimization failed")
    temperature = float(opt.x)
    probs = softmax(scores/temperature,axis=1)
    lo, hi = x[fit].min(axis=0), x[fit].max(axis=0)
    outside = np.any((x<lo)|(x>hi),axis=1)
    cutoff = select_cutoff(probs[policy],y[policy],outside[policy])
    payload = dict(format="steel-linear-v1",features=FEATURES, labels=LABELS,
                   mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(),
                   coefficient=model.coef_.tolist(), intercept=model.intercept_.tolist(),
                   min=lo.tolist(), max=hi.tolist(), temperature=temperature, cutoff=cutoff,
                   dataset_sha256=ARCHIVE_SHA,sklearn_version=sklearn.__version__,
                   numpy_version=np.__version__,scipy_version=scipy.__version__,
                   seeds=[1601,1602,1603])
    payload["model_id"] = digest(encoded(payload))
    majority = int(np.bincount(y[fit]).argmax())
    evaluation = dict(model_id=payload["model_id"],labels=LABELS,
                      counts={k:len(v) for k,v in split.items()},
                      test=metrics(y[test],probs[test].argmax(axis=1)),
                      majority_baseline=metrics(y[test],np.full(len(test),majority)),
                      test_nll_raw=nll(scores[test],y[test],1),
                      test_nll_scaled=nll(scores[test],y[test],temperature),
                      temperature=temperature, cutoff=cutoff,
                      policy_selection=selection_metrics(y[policy],probs[policy],outside[policy],cutoff),
                      test_selection=selection_metrics(y[test],probs[test],outside[test],cutoff))
    out.parent.mkdir(parents=True,exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".steel-train-",dir=out.parent))
    try:
        def key(i):
            return f"uci-{i+1:04d}"
        write_json(stage/"model.json",payload)
        write_json(stage/"evaluation.json",evaluation)
        table(stage/"splits.csv",["case_id","split","label"],
              ((key(i),name,LABELS[y[i]]) for name,ids in split.items() for i in sorted(ids)))
        accepted = gate(probs,outside,cutoff)
        table(stage/"test_predictions.csv",["case_id","true_label","model_label","in_training_range","accepted",*LABELS],
              ((key(i),LABELS[y[i]],LABELS[probs[i].argmax()],int(not outside[i]),int(accepted[i]),*probs[i]) for i in sorted(test)))
        # Fixed seeded order, samples drawn only from held-out cases.
        table(stage/"example.csv",["case_id",*FEATURES], ((key(i),*x[i]) for i in test[:12]))
        stage.rename(out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return evaluation


def load_model(path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload,dict):
        raise ValueError("expected model object")
    provided = payload.pop("model_id",None)
    if provided != digest(encoded(payload)) or payload.get("format") != "steel-linear-v1":
        raise ValueError("model integrity or format mismatch")
    if payload.get("features") != FEATURES or payload.get("labels") != LABELS:
        raise ValueError("model taxonomy differs from steel-linear-v1")
    for key,shape in (("coefficient",(7,27)),("intercept",(7,)),("scale",(27,)),("mean",(27,)),("min",(27,)),("max",(27,))):
        data = np.asarray(payload.get(key),dtype=float)
        if data.shape != shape or not np.isfinite(data).all():
            raise ValueError(f"invalid model field {key}")
    if min(payload["scale"]) <= 0 or not 0 < payload["temperature"] <= 10:
        raise ValueError("invalid standardization or temperature")
    if payload["cutoff"] is not None and not 0 <= payload["cutoff"] <= 1:
        raise ValueError("invalid review threshold")
    payload["model_id"]=provided
    return payload


def predict(model, values):
    x = np.asarray(values,dtype=float)
    if x.shape != (27,) or not np.isfinite(x).all():
        raise ValueError("expected 27 finite numbers")
    grade = (x[FEATURES.index("TypeOfSteel_A300")], x[FEATURES.index("TypeOfSteel_A400")])
    if grade not in ((1, 0), (0, 1)):
        raise ValueError(f"TypeOfSteel_A300 and TypeOfSteel_A400 must be (1,0) or (0,1); got ({grade[0]:g},{grade[1]:g})")
    for lower, upper in (("X_Minimum", "X_Maximum"), ("Y_Minimum", "Y_Maximum"),
                         ("Minimum_of_Luminosity", "Maximum_of_Luminosity")):
        lo, hi = x[FEATURES.index(lower)], x[FEATURES.index(upper)]
        if lo > hi:
            raise ValueError(f"{lower} ({lo:g}) exceeds {upper} ({hi:g}); correct the measurements")
    with np.errstate(over="ignore",invalid="ignore"):
        z=(x-model["mean"])/model["scale"]
    if np.any(np.abs(z) > 1e10):
        raise ValueError("measurement outside the numeric scoring domain")
    w = np.asarray(model["coefficient"])
    t = model["temperature"]
    scores = (w@z + model["intercept"])/t
    p = softmax(scores)
    order = np.argsort(-scores,kind="stable")
    a,b = order[:2]
    outside = [name for name, value, lo, hi in zip(FEATURES,x,model["min"],model["max"]) if value < lo or value > hi]
    reasons = []
    if outside:
        reasons.append("outside_training_range")
    if model["cutoff"] is None or p[a] < model["cutoff"]:
        reasons.append("below_confidence_policy")
    return dict(model_id=model["model_id"], ranking=[(LABELS[i],float(p[i])) for i in order],
                action="defer" if reasons else "suggest",reasons=reasons,
                outside_training_range=outside, cutoff=model["cutoff"],logit_margin=float(scores[a]-scores[b]),
                intercept_margin=float((model["intercept"][a]-model["intercept"][b])/t),
                contributions=dict(zip(FEATURES,((w[a]-w[b])*z/t).tolist())))


def connect_db(db, create=False):
    path = Path(db)
    if not create and not path.is_file():
        raise ValueError("queue does not exist")
    conn = sqlite3.connect(path,timeout=10)
    try:
        conn.row_factory=sqlite3.Row
        conn.execute("pragma foreign_keys=on")
        conn.execute("begin immediate" if create else "begin")
        app_id=conn.execute("pragma application_id").fetchone()[0]
        if app_id == 0 and create and not conn.execute("select 1 from sqlite_master limit 1").fetchone():
            conn.execute(f"pragma application_id={APP_ID}")
            conn.execute("create table cases(id text primary key, model_id text not null, measurements text not null, prediction text not null, revision integer not null default 0)")
            conn.execute("create table reviews(id text references cases(id), revision integer, label text not null, note text not null, recorded_at text default (strftime('%Y-%m-%dT%H:%M:%fZ','now')), primary key(id,revision))")
        elif app_id != APP_ID:
            raise ValueError("file is not a Steel Triage queue")
        return conn
    except BaseException:
        conn.close()
        raise


def ingest(db, model, sample):
    count=0
    skipped=0
    with Path(sample).open(encoding="utf-8-sig",newline="") as f, closing(connect_db(db,True)) as conn, conn:
        reader=csv.DictReader(f)
        if sorted(reader.fieldnames or []) != sorted(["case_id",*FEATURES]):
            raise ValueError("header requires case_id and every named measurement exactly once")
        seen=set()
        for line,r in enumerate(reader,2):
            ident=(r["case_id"] or "").strip()
            if not ident or ident in seen or None in r or None in r.values():
                raise ValueError(f"line {line}: incomplete, extra or duplicate row ID")
            seen.add(ident)
            try:
                values=[float(r[k]) for k in FEATURES]
                pred=predict(model,values)
            except ValueError as exc:
                raise ValueError(f"line {line} ({ident}): {exc}") from exc
            raw=encoded(values).decode()
            old=conn.execute("select model_id,measurements from cases where id=?",(ident,)).fetchone()
            if old:
                if tuple(old)!=(model["model_id"],raw):
                    raise ValueError(f"case {ident} already exists with different model or measurements")
                skipped+=1
            else:
                conn.execute("insert into cases(id,model_id,measurements,prediction) values(?,?,?,?)",
                             (ident,model["model_id"],raw,encoded(pred).decode()))
                count+=1
        if not seen:
            raise ValueError("input contains no measurements")
    return dict(added=count, unchanged=skipped)


def detail(db, ident):
    with closing(connect_db(db)) as conn:
        case=conn.execute("select * from cases where id=?",(ident,)).fetchone()
        if not case:
            raise ValueError(f"unknown case {ident}")
        history=[dict(r) for r in conn.execute("select revision,label,note,recorded_at from reviews where id=? order by revision",(ident,))]
        return dict(case_id=ident,revision=case["revision"],measurements=dict(zip(FEATURES,json.loads(case["measurements"]))),
                    prediction=json.loads(case["prediction"]),review_history=history)


def review(db, ident, expected, label, note):
    if label not in LABELS or expected < 0:
        raise ValueError("invalid reviewer label or revision")
    if not Path(db).is_file():
        raise ValueError("queue does not exist")
    with closing(connect_db(db,True)) as conn, conn:
        result=conn.execute("update cases set revision=revision+1 where id=? and revision=?",(ident,expected))
        if not result.rowcount:
            raise ValueError("unknown case or stale revision; reopen the case before editing")
        conn.execute("insert into reviews(id,revision,label,note) values(?,?,?,?)",(ident,expected+1,label,note))
    return dict(case_id=ident,revision=expected+1,label=label)


def export_queue(db, out, action=None, max_confidence=1.0):
    if not 0 <= max_confidence <= 1:
        raise ValueError("max-confidence must be between 0 and 1")
    if action not in (None, "defer", "suggest"):
        raise ValueError("action must be defer or suggest")
    out=Path(out)
    if out.exists():
        raise ValueError("export destination already exists")
    # Exclusive creation avoids clobbering databases and source inputs.
    with closing(connect_db(db)) as conn, out.open("x",newline="",encoding="utf-8") as f:
        w=csv.writer(f)
        w.writerow(["case_id","revision","action","model_label","top_probability","runner_up","reasons","outside_training_range","review_label","review_note","model_id"])
        count=0
        for r in conn.execute("select c.*,r.label,r.note from cases c left join reviews r on c.id=r.id and c.revision=r.revision order by c.id"):
            p=json.loads(r["prediction"])
            if action is not None and p["action"] != action:
                continue
            if p["ranking"][0][1] > max_confidence:
                continue
            w.writerow([r["id"],r["revision"],p["action"],*p["ranking"][0],p["ranking"][1][0],",".join(p["reasons"]),",".join(p["outside_training_range"]),r["label"],r["note"],r["model_id"]])
            count+=1
    return dict(exported=count,path=str(out))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest="action",required=True)
    p=subs.add_parser("train",help="fit and evaluate a fresh model bundle")
    p.add_argument("out",type=Path);p.add_argument("--archive",type=Path,default=DEFAULT_ARCHIVE)
    p=subs.add_parser("ingest",help="score a measurement CSV atomically")
    p.add_argument("db",type=Path);p.add_argument("model",type=Path);p.add_argument("csv",type=Path)
    p=subs.add_parser("show",help="reopen a case with all contributions and decisions")
    p.add_argument("db",type=Path);p.add_argument("case_id")
    p=subs.add_parser("review",help="record or amend a reviewer label")
    p.add_argument("db",type=Path);p.add_argument("case_id");p.add_argument("--revision",required=True,type=int)
    p.add_argument("--label",choices=LABELS,required=True);p.add_argument("--note",default="")
    p=subs.add_parser("export",help="export current queue summary to a new CSV")
    p.add_argument("db",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--action", dest="filter_action", choices=["defer", "suggest"], help="only rows with this scoring action")
    p.add_argument("--max-confidence", type=float, default=1.0, help="maximum top probability, inclusive")
    a=parser.parse_args(argv)
    try:
        if a.action=="train":
            ev=train(a.archive,a.out)
            result=dict(output=str(a.out), macro_f1=ev["test"]["macro_f1"],**ev["test_selection"])
        elif a.action=="ingest":
            result=ingest(a.db,load_model(a.model),a.csv)
        elif a.action=="show":
            result=detail(a.db,a.case_id)
        elif a.action=="review":
            result=review(a.db,a.case_id,a.revision,a.label,a.note)
        else:
            result=export_queue(a.db,a.out,a.filter_action,a.max_confidence)
        print(json.dumps(result,indent=2,ensure_ascii=False))
    except (ValueError, OSError, sqlite3.Error, csv.Error, BadZipFile) as exc:
        parser.exit(2,f"steel: {exc}\n")

if __name__ == "__main__":
    main()
