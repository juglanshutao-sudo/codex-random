"""Train, align and review untimed bilingual documents. UTF-8 throughout."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from needle import align, fingerprint, fit, MOVES, segments


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def output(value, path):
    body = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n"
    if path:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=Path(path).parent, delete=False) as f:
            f.write(body)
        Path(f.name).replace(path)
    else:
        print(body, end="")


def unpack(doc):
    source, target, gold = [], [], []
    for link in doc["links"]:
        i,j = len(source),len(target)
        s,t = segments(link["s"]),segments(link["t"])
        if (len(s),len(t)) not in MOVES:
            raise ValueError("unsupported gold link")
        source.extend(s)
        target.extend(t)
        gold.append((i,len(source),j,len(target)))
    return source,target,gold


def metrics(correct, pred, gold):
    return {"correct": correct,"predicted":pred,"gold":gold,
            "precision": correct/pred if pred else float(not gold),
            "recall": correct/gold if gold else float(not pred),
            "f1": 2*correct/(pred+gold) if pred+gold else 1.}


def assess(predicted, gold):
    return metrics(len(set(gold).intersection(map(tuple,predicted))), len(predicted), len(gold))


def ordinal(n,m):
    links = []
    for i in range(max(n,m)):
        links.append((min(i,n),min(i+1,n),min(i,m),min(i+1,m)))
    return links


def fixed_model():
    # A predeclared, realistic untrained competitor with the identical search
    # space. Shifting both systems' data in the same way keeps inputs matched.
    return {"format":"needle.length.v1","sigma":.25,"ratio":1.,
            "priors": dict(zip(("1:1","1:2","2:1","1:0","0:1","2:2"),
                               (.86,.05,.05,.015,.015,.01)))}


def evaluate(model, docs):
    if not docs:
        raise ValueError("empty evaluation corpus")
    ids = [d["id"] for d in docs]
    if len(set(ids)) != len(ids) or set(model["train_ids"]).intersection(ids):
        raise ValueError("evaluation documents must have unique ids disjoint from training")
    rows, totals = [], {}
    for doc in docs:
        src,tgt,gold = unpack(doc)
        row = {"id": doc["id"]}
        for name, test_model in [("ordinal", None), ("fixed_dp",fixed_model()), ("trained_dp",model)]:
            if test_model is None:
                pred = ordinal(len(src), len(tgt))
            else:
                pred = [l["span"] for l in align(src,tgt,test_model)["links"]]
            score = assess(pred,gold)
            totals.setdefault(name,Counter()).update({k:score[k] for k in ("correct","predicted","gold")})
            row[name] = score
        rows.append(row)
    return {"corpus_sha256":fingerprint(docs),"model_sha256":fingerprint(model),
            "documents": rows,"micro":{k:metrics(v['correct'],v['predicted'],v['gold']) for k,v in totals.items()}}


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd",required=True)
    for name, args, helptext in [
        ("train", ["corpus"], "fit a model to labeled parallel links"),
        ("align", ["model","source","target"], "align one segment per line in each document"),
        ("review", ["alignment"], "display inferred links, least certain first"),
        ("score", ["alignment","corpus","id"], "rescore a saved alignment against one gold document"),
        ("evaluate", ["model","corpus"], "compare three systems on held-out documents"),
    ]:
        cmd = sub.add_parser(name,help=helptext)
        for a in args:
            cmd.add_argument(a)
        if name == "align":
            cmd.add_argument("--locks", help="document-bound JSON with reviewer-selected spans")
        if name != "review":
            cmd.add_argument("-o","--output", help="JSON destination, defaults to stdout")
    return p


def main(args=None):
    p = parser()
    a = p.parse_args(args)
    try:
        if a.cmd == "train":
            result = fit(read(a.corpus))
        elif a.cmd == "align":
            s,t = [Path(f).read_text(encoding="utf-8-sig").splitlines() for f in (a.source,a.target)]
            locks = []
            if a.locks:
                lockfile = read(a.locks)
                if lockfile["document_sha256"] != fingerprint([s,t]):
                    raise ValueError("locks belong to different input text")
                locks = lockfile["locks"]
            result = align(s,t,read(a.model),locks)
        elif a.cmd == "evaluate":
            result = evaluate(read(a.model),read(a.corpus))
        elif a.cmd == "score":
            aligned = read(a.alignment)
            matching = [doc for doc in read(a.corpus) if doc["id"] == a.id]
            if len(matching)!=1:
                raise ValueError("gold document id missing or repeated")
            s,t,gold = unpack(matching[0])
            if aligned["document_sha256"] != fingerprint([s,t]):
                raise ValueError("gold text differs from aligned text")
            result = assess([l["span"] for l in aligned["links"]],gold)
        else:
            aligned = read(a.alignment)
            print(f"document_sha256 {aligned['document_sha256']}")
            for link in sorted(aligned["links"], key=lambda l: l["posterior"]):
                print(f"{link['span']}  posterior={link['posterior']:.3f}  {link['status']}")
                print("  EN/S", " | ".join(link["source"]) or "∅")
                print("  FR/T", " | ".join(link["target"]) or "∅")
            if aligned["alternative"]:
                print("Alternative path", aligned["alternative"]["spans"])
            return
        output(result, a.output)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as e:
        p.exit(2,f"needle: {e}\n")


if __name__ == "__main__":
    main()
