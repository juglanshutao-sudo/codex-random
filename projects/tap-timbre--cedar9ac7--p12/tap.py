#!/usr/bin/env python3
"""Tap Timbre · inspect, audition and teach an offline impact-material classifier."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

import numpy as np
from scipy.io import wavfile

from acoustics import SR, clip, event, read_wav
from learner import KNOWN, classify, corpus, fingerprint, train


def local_rows(db):
    if not db.exists():
        return []
    with sqlite3.connect(db) as con:
        return [json.loads(s) for (s,) in con.execute("select row_json from teaching order by id")]


def store(db, row, snippet):
    db.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(db,timeout=20) as con:
        con.execute("create table if not exists teaching (id text primary key, row_json text not null, pcm blob not null)")
        con.execute("insert into teaching values(?,?,?) on conflict(id) do update set row_json=excluded.row_json,pcm=excluded.pcm",
                    (row["id"],json.dumps(row),snippet.astype("<f4").tobytes()))


def protect_export(path, sources):
    for source in sources:
        if path.resolve() == source.resolve() or (path.exists() and source.exists() and path.samefile(source)):
            raise ValueError("export would overwrite a source recording or the private teaching database")


def write_clip(path, x):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav",dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
    try:
        wavfile.write(tmp, SR, np.int16(np.clip(x,-1,1)*32767))
        rate,y=wavfile.read(tmp)
        if rate!=SR or len(y)!=len(x):
            raise ValueError("failed to verify exported clip")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state",type=Path,default=Path("tap-state.sqlite"),help="private teaching database")
    sub=p.add_subparsers(dest="cmd",required=True)
    for cmd in ("predict","teach"):
        c=sub.add_parser(cmd)
        c.add_argument("wav",type=Path)
        c.add_argument("--at",type=float,help="approximate event time in seconds; otherwise strongest onset")
        if cmd=="predict":
            c.add_argument("--clip",type=Path,help="export the analyzed event for audition")
        else:
            c.add_argument("--label",required=True,choices=KNOWN)
            c.add_argument("--group",required=True,help="shared acquisition session name")
    listen=sub.add_parser("listen")
    listen.add_argument("id",help="example ID from predict")
    listen.add_argument("--cache",type=Path,default=Path("audio-cache"))
    listen.add_argument("--out",type=Path)
    listen.add_argument("--play",action="store_true",help="play through ffplay")
    args=p.parse_args()
    try:
        all_events=corpus()
        rows=[r for r in all_events if r["label"] in KNOWN]
        local=local_rows(args.state)
        if args.cmd=="listen":
            if not (args.out or args.play):
                raise ValueError("choose --out or --play")
            sources=[args.state]
            if args.id.startswith("user-"):
                if not args.state.exists():
                    raise ValueError("local exemplar not found in this state")
                with sqlite3.connect(args.state) as con:
                    result=con.execute("select pcm from teaching where id=?",(args.id,)).fetchone()
                if not result:
                    raise ValueError("unknown local exemplar")
                snippet=np.frombuffer(result[0],dtype="<f4")
            else:
                row=next((r for r in all_events if r["id"]==args.id),None)
                if row is None:
                    raise ValueError("unknown corpus exemplar ID")
                source=args.cache/(row["recording"]+".wav")
                if not source.is_file():
                    raise ValueError(f"source audio absent: restore with python corpus.py {args.cache} --only {row['recording']}")
                sources.append(source)
                snippet=clip(read_wav(source),round(row["anchor"]*SR))
            with tempfile.TemporaryDirectory() as d:
                path=args.out or Path(d)/"event.wav"
                protect_export(path,sources)
                write_clip(path,snippet)
                if args.play:
                    subprocess.run(["ffplay","-v","error","-nodisp","-autoexit",str(path)],check=True)
                print(json.dumps({"event":args.id,"duration_s":len(snippet)/SR,"output":str(args.out) if args.out else None}))
            return 0
        if args.cmd=="predict" and args.clip:
            protect_export(args.clip,[args.state,args.wav])
        x=read_wav(args.wav)
        try:
            at,snippet,v=event(x,args.at)
        except ValueError as exc:
            if args.cmd=="predict" and "silent" in str(exc):
                print(json.dumps({"decision":"unknown","candidate":None,"reasons":[str(exc)],"examples":[]}))
                return 0
            raise
        before=rows+local
        if args.cmd=="predict":
            if args.clip:
                write_clip(args.clip,snippet)
            response=classify(train(before),before,v)[0]
            response.update(anchor_s=round(at,6),model=fingerprint(before))
        else:
            group=args.group.strip()
            if not group or len(group)>120:
                raise ValueError("group must contain 1–120 characters")
            sid="user-"+hashlib.sha256(snippet.astype("<f4").tobytes()).hexdigest()[:20]
            old=next((r for r in local if r["id"]==sid),None)
            row=dict(id=sid,recording=sid,group="local/"+group,label=args.label,seconds=round(at,6),anchor=at,v=v.tolist())
            store(args.state,row,snippet)
            after=rows+local_rows(args.state)
            response={"action":"relabel" if old else "add","previous_label":old["label"] if old else None,
                      "id":sid,"label":args.label,"group":group,"before_model":fingerprint(before),
                      "after_model":fingerprint(after),"known_events":len(after),
                      "training_replay":classify(train(after),after,v)[0]}
        print(json.dumps(response,indent=2,ensure_ascii=False))
        return 0
    except (ValueError, OSError, sqlite3.Error, subprocess.SubprocessError) as exc:
        print(f"tap: {exc}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
