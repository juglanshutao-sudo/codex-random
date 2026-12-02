"""Paired document-held-out evaluation. All layouts reuse the same source passages."""
import argparse
import json
from collections import Counter
from pathlib import Path
from model import Scorer, decode, fingerprint_doc, normalize, train


def evaluate(training, held):
    model = train(training)
    train_authors = set(model["counts"])
    if len(train_authors) != 2 or {d["author"] for d in held} != train_authors:
        raise ValueError("paired evaluation requires exactly two matching training and held authors")
    by_author = [[d for d in held if d["author"] == a] for a in sorted(train_authors)]
    if len(by_author[0]) != len(by_author[1]):
        raise ValueError("paired evaluation requires equally many held essays per author")
    all_docs = training+held
    if len({d['id'] for d in all_docs}) != len(all_docs):
        raise ValueError("duplicate document IDs across evaluation")
    seen = {normalize(p) for d in training for p in d['paragraphs']}
    seen_hashes = set(model['fingerprints'])
    for d in held:
        if fingerprint_doc(d['paragraphs']) in seen_hashes or any(normalize(p) in seen for p in d['paragraphs']):
            raise ValueError("held-out text overlaps")
    s = Scorer(model)
    sources = {d['id']:[(d['id'],i,d['author'],s.row(p)) for i,p in enumerate(d['paragraphs'],1)] for d in held}
    authors = sorted(s.authors)
    # All layouts preserve each source essay's internal order.
    blocks = list(zip(*(sorted(d['id'] for d in held if d['author']==a) for a in authors)))
    layouts = {}
    for x,y in blocks:
        a,b = sources[x],sources[y]
        if not a or len(a) != len(b):
            raise ValueError("paired essays must have the same nonzero paragraph count")
        layouts[f"block/{x}+{y}"] = a+b
        layouts[f"alternate/{x}+{y}"] = [item for pair in zip(a,b) for item in pair]
        layouts["single/"+x] = a
        layouts["single/"+y] = b
    majority = Counter(d["author"] for d in training for _ in d["paragraphs"]).most_common(1)[0][0]
    results=[]
    for name,seq in layouts.items():
        labels=[x[2] for x in seq]; rows=[x[3] for x in seq]
        paths={"constant": [majority]*len(seq), "independent":decode(rows,0), "sequence":decode(rows,6)}
        def boundaries(xs):
            return {i+1 for i in range(1,len(xs)) if xs[i]!=xs[i-1]}
        gold=boundaries(labels)
        scores={}
        for k,v in paths.items():
            predicted=boundaries(v)
            scores[k]={"correct":sum(a==b for a,b in zip(v,labels)),"n":len(labels),"tp":len(predicted & gold),
                       "fp":len(predicted-gold),"fn":len(gold-predicted)}
        results.append({"layout":name,"source":[f"{x[0]}:{x[1]}" for x in seq],"labels":labels,"paths":paths,
                        "metrics":scores})
    return results

if __name__ == "__main__":
    p=argparse.ArgumentParser();p.add_argument("training");p.add_argument("held");args=p.parse_args()
    print(json.dumps(evaluate(*(json.loads(Path(f).read_text()) for f in [args.training,args.held])), indent=2))
