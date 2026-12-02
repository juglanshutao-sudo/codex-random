"""Auditable, offline multinomial text routing. Requires Python 3.10+."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata


def tokens(text):
    """Casefold Unicode, keep Latin words and treat each Han character as a token."""
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.findall(r"[\u3400-\u9fff]|(?:(?![\u3400-\u9fff])[^\W_])+", text)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def save(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False,
                                     encoding="utf-8") as f:
        tmp = f.name
        try:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            os.unlink(tmp)
            raise
    try:
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def read_rows(path, labeled=False):
    rows = []
    seen = set()
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        keys = ("id", "text", "label") if labeled else ("id", "text")
        if not isinstance(row, dict) or any(not isinstance(row.get(k), str)
                or not row[k].strip() for k in keys):
            raise ValueError(f"{path}:{n}: expected nonempty strings {keys}")
        if "source" in row and not isinstance(row["source"], str):
            raise ValueError(f"{path}:{n}: expected a string source")
        if row["id"] in seen:
            raise ValueError(f"{path}:{n}: duplicate ID {row['id']}")
        seen.add(row["id"])
        rows.append(row)
    if not rows:
        raise ValueError(f"{path}: empty input")
    return rows


class Router:
    def __init__(self, rows):
        self.rows = rows
        self.documents = Counter()
        self.term_counts = defaultdict(Counter)
        self.sources = defaultdict(lambda: defaultdict(list))
        self.vocab = set()
        for row in rows:
            label = row["label"]
            terms = tokens(row["text"])
            if not terms:
                raise ValueError(f"{row['id']}: no training terms")
            self.documents[label] += 1
            self.term_counts[label].update(terms)
            self.vocab.update(terms)
            for term in set(terms):
                self.sources[label][term].append(row["id"])
        if len(self.documents) < 2:
            raise ValueError("training requires at least two classes")
        self.normalizer = {c: v.total() + len(self.vocab) for c,v in self.term_counts.items()}

    def predict(self, row, *, minimum_odds=4.0):
        terms = Counter(tokens(row["text"]))
        known = {t:n for t,n in terms.items() if t in self.vocab}
        def likelihood(c, t):
            return math.log((self.term_counts[c][t]+1) / self.normalizer[c])
        scores = {c: math.log(n / len(self.rows)) +
                  sum(k * likelihood(c,t) for t,k in known.items())
                  for c,n in self.documents.items()}
        order = sorted(scores, key=lambda c:(-scores[c], c))
        top, other = order[:2]
        margin = scores[top]-scores[other]
        known_count = sum(known.values())
        coverage = known_count / max(1,terms.total())
        reasons = []
        if known_count < 2 or coverage < 0.35:
            reasons.append("insufficient_known_terms")
        if margin < math.log(minimum_odds):
            reasons.append("close_scores")
        factors = sorted((dict(term=t, count=k, log_odds=k*(likelihood(top,t)-likelihood(other,t)),
                               winner_examples=self.sources[top].get(t,[])[:3],
                               runner_examples=self.sources[other].get(t,[])[:3])
                          for t,k in known.items()),key=lambda r:(-abs(r["log_odds"]),r["term"]))
        return dict(id=row["id"],text=row["text"],decision="review" if reasons else "route",
                    proposed=top,runner_up=other,reasons=reasons,coverage=coverage,
                    margin_log_odds=margin,prior_log_odds=math.log(self.documents[top]/self.documents[other]),
                    scores=scores,factors=factors,unseen=sorted(terms.keys()-known.keys()))


def snapshot(rows, changes):
    body = dict(format=1,rows=rows,history=changes)
    Router(rows)
    return dict(body, revision=digest(body))


def load_model(path):
    obj=json.loads(Path(path).read_text(encoding="utf-8"))
    fields = {"format", "rows", "history", "revision"}
    if not isinstance(obj, dict) or set(obj) != fields:
        raise ValueError("invalid model snapshot: expected format, rows, history and revision")
    if type(obj["format"]) is not int or obj["format"] != 1:
        raise ValueError("unsupported model snapshot format")
    rows = obj["rows"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("invalid model rows: expected a nonempty list")
    ids = set()
    labels = set()
    for pos, row in enumerate(rows):
        if (not isinstance(row, dict) or any(not isinstance(row.get(k), str)
                or not row[k].strip() for k in ("id", "text", "label"))
                or row["id"] in ids or not tokens(row["text"])
                or ("source" in row and not isinstance(row["source"], str))):
            raise ValueError(f"invalid model training row at index {pos}")
        ids.add(row["id"])
        labels.add(row["label"])
    if len(labels) < 2:
        raise ValueError("invalid model rows: at least two classes required")
    history = obj["history"]
    if not isinstance(history, list):
        raise ValueError("invalid model history: expected a list")
    for pos, event in enumerate(history):
        if (not isinstance(event, dict) or set(event) != {"id","before","after","parent"}
                or not isinstance(event["id"],str) or event["id"] not in ids
                or not isinstance(event["after"],str) or not event["after"].strip()
                or (event["before"] is not None and not isinstance(event["before"], str))
                or not isinstance(event["parent"],str)
                or not re.fullmatch("[0-9a-f]{64}",event["parent"])):
            raise ValueError(f"invalid model history at index {pos}")
    body = {k:v for k,v in obj.items() if k != "revision"}
    if obj["revision"] != digest(body):
        raise ValueError("inconsistent model revision digest")
    return obj


def dumps(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+"\n"


def evaluate(router, test):
    train_ids={r["id"] for r in router.rows}
    train_text={tuple(tokens(r["text"])) for r in router.rows}
    counts=Counter()
    confusion=defaultdict(Counter)
    excluded=[]
    outputs=[]
    for r in test:
        if r["id"] in train_ids or tuple(tokens(r["text"])) in train_text:
            excluded.append(r["id"])
            continue
        pred=router.predict(r)
        actual=r["label"]
        is_routed=pred["decision"]=="route"
        correct=pred["proposed"]==actual
        counts.update({"scored":1,"routed":int(is_routed),"top_correct":int(correct),
                       "route_correct":int(is_routed and correct)})
        confusion[actual][pred["proposed"] if is_routed else "[review]"]+=1
        outputs.append([r["id"],actual,pred["proposed"],pred["decision"]])
    if not counts["scored"]:
        raise ValueError("no independent evaluation rows after overlap filter")
    return dict(counts=counts,coverage=counts["routed"]/counts["scored"],
                routed_accuracy=counts["route_correct"]/counts["routed"] if counts["routed"] else None,
                top1_accuracy=counts["top_correct"]/counts["scored"],
                excluded_overlap=excluded,confusion=confusion,decisions=outputs)


def run(args):
    if args.cmd=="train":
        obj=snapshot(read_rows(args.input,True),[])
    else:
        old=load_model(args.model)
        router=Router(old["rows"])
        if args.cmd=="predict":
            results=[dict(router.predict(row),revision=old["revision"]) for row in read_rows(args.input)]
            save(args.out,"".join(json.dumps(r,ensure_ascii=False)+"\n" for r in results))
            return
        if args.cmd=="evaluate":
            obj=dict(evaluate(router,read_rows(args.input,True)),revision=old["revision"])
        else:
            updates=read_rows(args.input,True)
            indexed={r["id"]:r for r in old["rows"]}
            changes=[]
            for r in updates:
                if r.get("reviewed_revision")!=old["revision"]:
                    raise ValueError(f"{r['id']}: review names a different model revision")
                prev=indexed.get(r["id"])
                if prev and prev["text"]!=r["text"]:
                    raise ValueError(f"{r['id']}: cannot change existing source text")
                if r["label"] not in router.documents:
                    raise ValueError(f"{r['id']}: unknown review label")
                if prev and r["label"]==prev["label"]:
                    raise ValueError(f"{r['id']}: identical correction")
                indexed[r["id"]]=dict(id=r["id"],text=r["text"],label=r["label"],
                                       source=prev.get("source","") if prev else r.get("source","review"))
                changes.append(dict(id=r["id"],before=prev["label"] if prev else None,
                                    after=r["label"],parent=old["revision"]))
            obj=snapshot(list(indexed.values()),old["history"]+changes)
    save(args.out,dumps(obj))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest="cmd",required=True)
    for cmd in ("train","predict","evaluate","correct"):
        p=subs.add_parser(cmd)
        if cmd!="train":
            p.add_argument("model",type=Path)
        p.add_argument("input",type=Path)
        p.add_argument("out",type=Path)
    args=parser.parse_args()
    try:
        paths=[args.input]+([args.model] if hasattr(args,"model") else [])
        if args.out.resolve() in {p.resolve() for p in paths}:
            raise ValueError("output must differ from inputs and parent model")
        run(args)
    except (ValueError,OSError,KeyError,TypeError) as e:
        parser.exit(2,f"dispatch-desk: {e}\n")


if __name__=="__main__":
    main()
