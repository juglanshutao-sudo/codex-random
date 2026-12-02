"""Train, analyze, revise and export a paragraph-by-paragraph attribution."""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path

from model import Scorer, review_path, normalize, train


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, data):
    target = Path(path)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as f:
        name = f.name
        try:
            json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
        except BaseException:
            os.unlink(name)
            raise
    try:
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)


def analyze(model, raw, penalty):
    text = raw.decode("utf-8-sig").replace("\r\n","\n").replace("\r","\n")
    paragraphs = [p.strip() for p in re.split(r"\n[^\S\n]*\n",text) if p.strip()]
    scorer = Scorer(model)
    rows = [scorer.row(p) for p in paragraphs]
    path, gaps = review_path(rows, penalty)
    entries = []
    for i,(p,row,author) in enumerate(zip(paragraphs,rows,path),1):
        n = len(normalize(p))
        entries.append({"paragraph":i,"text":p,"model_author":author,
                        "alternative_author":gaps[i-1][0],"path_gap_nats":round(gaps[i-1][1],6),
                        "bits_per_character":{a:round(-v/(math.log(2)*n),6) for a,v in row.items()},
                        "unknown_characters":sum(c not in scorer.vocab for c in normalize(p)),"revisions":[]})
    return {"format":"scribe-case-1","manuscript_sha256":hashlib.sha256(raw).hexdigest(),
            "training_documents":model["documents"],"authors":scorer.authors,
            "switch_cost_nats":penalty,"paragraphs":entries}


def effective(entry):
    return entry["revisions"][-1]["author"] if entry["revisions"] else entry["model_author"]


def case(path):
    c = read(path)
    if not isinstance(c,dict) or c.get("format") != "scribe-case-1":
        raise ValueError("expected a scribe case JSON")
    if "?" in c["authors"]:
        raise ValueError("case contains reserved author '?'; rename the training author and reanalyze")
    return c


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest="command",required=True)
    t = cmds.add_parser("train"); t.add_argument("documents"); t.add_argument("output")
    t.add_argument("--order",type=int,default=3)
    a = cmds.add_parser("analyze"); a.add_argument("model"); a.add_argument("manuscript"); a.add_argument("output")
    a.add_argument("--cost",type=float,default=6)
    r = cmds.add_parser("revise"); r.add_argument("case"); r.add_argument("paragraph",type=int)
    r.add_argument("author",help="candidate name or ? for unresolved"); r.add_argument("--reason",required=True)
    r.add_argument("--out",required=True)
    e = cmds.add_parser("export"); e.add_argument("case")
    s = cmds.add_parser("show"); s.add_argument("case")
    s.add_argument("--priority",action="store_true",help="show smallest whole-path revision costs first")
    args = p.parse_args()
    if args.command == "train":
        save(args.output,train(read(args.documents),args.order))
    elif args.command == "analyze":
        model = read(args.model)
        if model.get("format") != "scribe-model-1":
            raise ValueError("expected trained model")
        result=analyze(model,Path(args.manuscript).read_bytes(),args.cost)
        result["model_sha256"]=hashlib.sha256(Path(args.model).read_bytes()).hexdigest()
        save(args.output,result)
    else:
        c = case(args.case)
        if args.command == "revise":
            if not 1 <= args.paragraph <= len(c["paragraphs"]):
                raise ValueError("paragraph outside case")
            if args.author not in c["authors"]+["?"] or not args.reason.strip():
                raise ValueError("invalid author or empty revision reason")
            c["paragraphs"][args.paragraph-1]["revisions"].append({"author":args.author,"reason":args.reason})
            save(args.out,c)
        elif args.command == "export":
            w = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
            w.writerow(["paragraph","model_author","reviewed_author","change_before","reason","text"])
            last = None
            for b in c["paragraphs"]:
                author = effective(b)
                boundary = "" if last is None or "?" in (last,author) else int(last!=author)
                w.writerow([b["paragraph"],b["model_author"],author,boundary,
                            b["revisions"][-1]["reason"] if b["revisions"] else "",b["text"]])
                last = author
        else:
            entries = c["paragraphs"]
            if args.priority:
                if any("path_gap_nats" not in b for b in entries):
                    raise ValueError("this case predates priority scores; analyze the original manuscript again")
                entries = sorted(entries, key=lambda b:b["path_gap_nats"])
            for b in entries:
                print(f'{b["paragraph"]:3}  {effective(b):12}  {b["text"][:55]}')
                if args.priority:
                    if b["revisions"]:
                        print(f'     Model assignment {b["model_author"]}; editor decision {effective(b)}')
                    print(f'     Alternative {b["alternative_author"]}, whole-path gap {b["path_gap_nats"]:.3f} nats'
                          f', unknown characters {b["unknown_characters"]}')
                print("     "+", ".join(f"{a} {v:.3f} bpc" for a,v in b["bits_per_character"].items()))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
        sys.exit(f"scribe: {error}")
