"""Measure topic agreement after matching exchangeable factors on the union vocabulary."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from scipy.optimize import linear_sum_assignment
from threadpoolctl import threadpool_limits

from lantern import Model, records, train


def align(reference, other):
    words = {word: i for i, word in enumerate(sorted(set(reference.words) | set(other.words)))}

    def expand(model):
        result = np.zeros((len(model.h), len(words)))
        result[:, [words[w] for w in model.words]] = model.h
        return result

    similarity = expand(reference) @ expand(other).T
    rows, cols = linear_sum_assignment(-similarity)
    pairs = []
    for i, j in zip(rows, cols):
        def top(model, index):
            return {model.words[k] for k in np.argsort(-model.h[index], kind="stable")[:10]
                    if model.h[index,k] > 0}
        a, b = top(reference, i), top(other, j)
        pairs.append(dict(reference=int(i+1), alternative=int(j+1),
                          cosine=min(1.0, float(similarity[i,j])),
                          top10_jaccard=len(a & b) / len(a | b)))
    return pairs


def compare(ref, other, held):
    pairs = align(ref, other)
    match = {p["alternative"]:p["reference"] for p in pairs}
    paired = 0
    changed = []
    for r in held:
        a, b = ref.project(r), other.project(r)
        if a["topic"] is None or b["topic"] is None:
            continue
        paired += 1
        alt = match[b["topic"]]
        if a["topic"] != alt:
            changed.append({"id": r["id"], "reference_topic": a["topic"],
                            "aligned_alternative_topic": alt})
    return {"matched_topics":pairs, "paired_holdout":paired,
            "unassigned_in_either":len(held)-paired,
            "top1_agreement":(paired-len(changed))/paired if paired else None,
            "changed": changed}


def run(corpus, edition, seeds):
    ref = Model.load(edition/"model.json.gz")
    metrics = json.loads((edition/"metrics.json").read_text(encoding="utf-8"))
    if (metrics["model_sha256"] != ref.key
            or hashlib.sha256(corpus.read_bytes()).hexdigest() != metrics["corpus_sha256"]):
        raise ValueError("reference model or corpus does not match edition metrics")
    if not seeds or len(set(seeds)) != len(seeds) or metrics["seed"] in seeds:
        raise ValueError("use unique alternative seeds, different from reference")
    all_rows = records(corpus, True)
    held = [r for r in all_rows if r["split"] == "holdout"]
    groups = {r["group"] for r in all_rows if r["split"] == "train"}
    if len(groups) < 2:
        raise ValueError("need at least two training groups for omission check")
    ordered = sorted(groups,key=lambda g:(hashlib.sha256(g.encode()).digest(),g))
    omitted = ordered[:max(1,len(groups)//5)]
    reports = []
    with TemporaryDirectory() as name:
        work = Path(name)
        reduced = work/"reduced.jsonl"
        with reduced.open("w", encoding="utf-8") as f:
            for r in all_rows:
                if r["group"] not in omitted:
                    f.write(json.dumps(r, ensure_ascii=False)+"\n")
        settings = [("seed",seed,corpus) for seed in seeds]
        settings.append(("omit_groups",metrics["seed"],reduced))
        for num,(mode,seed,path) in enumerate(settings):
            dest = work/str(num)
            alt_metrics = train(path,dest,metrics["topics"],seed)
            alt = Model.load(dest/"model.json.gz")
            reports.append({"mode":mode,"seed":seed,"omitted_groups":omitted if mode=="omit_groups" else [],
                            "train_groups":alt_metrics["train_groups"], "fit":alt_metrics["fit"],
                            "relative_error":alt_metrics["relative_error"], **compare(ref,alt,held)})
    return {"reference_sha256":ref.key, "corpus_sha256":metrics["corpus_sha256"],
            "reference_seed":metrics["seed"], "holdout_paragraphs":len(held), "comparisons":reports}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("edition",type=Path)
    p.add_argument("--seeds",type=int,nargs="+",default=[17,59,211])
    args=p.parse_args()
    try:
        with threadpool_limits(limits=1):
            print(json.dumps(run(args.corpus,args.edition,args.seeds),ensure_ascii=False,indent=2,
                             allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,EOFError,RuntimeError) as exc:
        sys.exit(f"stability: {exc}")
