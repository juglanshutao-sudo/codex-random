"""Train, align and review untimed bilingual documents. UTF-8 throughout."""
import argparse
from collections import Counter
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from needle import align, fingerprint, fit, MOVES, segments


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_text(body, path):
    if path:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=Path(path).parent, delete=False) as f:
            f.write(body)
        Path(f.name).replace(path)
    else:
        print(body, end="")


def output(value, path):
    write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", path)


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


def validate_saved(result):
    if result["format"] != "needle.alignment.v1" or not isinstance(result["links"], list):
        raise ValueError("invalid saved alignment format")
    source, target = [], []
    for link in result["links"]:
        prob = link["posterior"]
        if type(prob) not in (int,float) or not math.isfinite(prob) or not 0 <= prob <= 1:
            raise ValueError("invalid saved posterior")
        if link["status"] not in ("locked", "inferred") or (link["status"] == "locked" and prob != 1):
            raise ValueError("invalid saved review status")
        span = link["span"]
        if not isinstance(span, list) or len(span) != 4 or any(type(i) is not int for i in span):
            raise ValueError("invalid saved span")
        a, b, c, d = span
        left, right = segments(link["source"]), segments(link["target"])
        if (a, c) != (len(source), len(target)) or (b-a, d-c) != (len(left),len(right)) or (b-a,d-c) not in MOVES:
            raise ValueError("noncontiguous or unsupported alignment span")
        source.extend(left)
        target.extend(right)
    if fingerprint([source,target]) != result["document_sha256"]:
        raise ValueError("saved alignment text or coverage disagrees with document hash")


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
    if "train_document_sha256" not in model:
        raise ValueError("retrain this model to enable document-content overlap checks")
    seen = set(model["train_document_sha256"])
    rows, totals = [], {}
    for doc in docs:
        src,tgt,gold = unpack(doc)
        signature = fingerprint([src, tgt])
        if signature in seen:
            raise ValueError("duplicate document content in training or evaluation")
        seen.add(signature)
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


def export_tmx(args):
    aligned = read(args.alignment)
    validate_saved(aligned)
    langs = args.source_lang, args.target_lang
    if any(not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", lang) for lang in langs):
        raise ValueError("use language tags such as en, fr or zh-Hant")
    if not 0 <= args.min_posterior <= 1:
        raise ValueError("--min-posterior must be in [0, 1]")
    root = ET.Element("tmx", version="1.4")
    ET.SubElement(root, "header", creationtool="Needle Align", creationtoolversion="3",
                  segtype="sentence", adminlang="en", srclang=langs[0], datatype="PlainText",
                  attrib={"o-tmf":"Needle Align"})
    body = ET.SubElement(root, "body")
    gaps, filtered = 0, 0
    for link in aligned["links"]:
        if not link["source"] or not link["target"]:
            gaps += 1
            continue
        if link["posterior"] < args.min_posterior or (args.locked_only and link["status"] != "locked"):
            filtered += 1
            continue
        span = "-".join(map(str,link["span"]))
        unit = ET.SubElement(body,"tu",tuid=f"{aligned['document_sha256'][:16]}-{span}")
        for tag, side in zip(langs, ("source", "target")):
            variant = ET.SubElement(unit,"tuv",{"{http://www.w3.org/XML/1998/namespace}lang":tag})
            ET.SubElement(variant,"seg").text = " ".join(link[side])
    ET.indent(root)
    xml = ET.tostring(root, encoding="unicode", xml_declaration=True)
    # ElementTree permits arbitrary input strings when serializing. Confirm
    # the finished XML is parseable before publishing it to disk or stdout.
    try:
        ET.fromstring(xml)
    except ET.ParseError as exc:
        raise ValueError("segments contain characters outside the XML character set") from exc
    write_text(xml+"\n", args.output)
    print(f"exported {len(body)} translation units; skipped {gaps} gap(s), {filtered} filtered", file=sys.stderr)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd",required=True)
    for name, args, helptext in [
        ("export", ["alignment"], "export accepted bilingual segments as TMX 1.4"),
        ("train", ["corpus"], "fit a model to labeled parallel links"),
        ("align", ["model","source","target"], "align one segment per line in each document"),
        ("review", ["alignment"], "display inferred links, least certain first"),
        ("score", ["alignment","corpus","id"], "rescore a saved alignment against one gold document"),
        ("evaluate", ["model","corpus"], "compare three systems on held-out documents"),
    ]:
        cmd = sub.add_parser(name,help=helptext)
        for a in args:
            cmd.add_argument(a)
        if name == "export":
            cmd.add_argument("--source-lang", required=True)
            cmd.add_argument("--target-lang", required=True)
            cmd.add_argument("--locked-only", action="store_true")
            cmd.add_argument("--min-posterior", type=float, default=0.)
        if name == "align":
            cmd.add_argument("--locks", help="document-bound JSON with reviewer-selected spans")
        if name != "review":
            cmd.add_argument("-o","--output", help="output destination, defaults to stdout")
    return p


def main(args=None):
    p = parser()
    a = p.parse_args(args)
    try:
        if a.cmd == "export":
            return export_tmx(a)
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
            validate_saved(aligned)
            matching = [doc for doc in read(a.corpus) if doc["id"] == a.id]
            if len(matching)!=1:
                raise ValueError("gold document id missing or repeated")
            s,t,gold = unpack(matching[0])
            if aligned["document_sha256"] != fingerprint([s,t]):
                raise ValueError("gold text differs from aligned text")
            result = assess([l["span"] for l in aligned["links"]],gold)
        else:
            aligned = read(a.alignment)
            validate_saved(aligned)
            print(f"document_sha256 {aligned['document_sha256']}")
            for link in sorted(aligned["links"], key=lambda l: l["posterior"]):
                print(f"{link['span']}  posterior={link['posterior']:.3f}  {link['status']}")
                print("  S", " | ".join(link["source"]) or "∅")
                print("  T", " | ".join(link["target"]) or "∅")
            if aligned["alternative"]:
                print("Alternative path", aligned["alternative"]["spans"])
            return
        output(result, a.output)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as e:
        p.exit(2,f"needle: {e}\n")


if __name__ == "__main__":
    main()
