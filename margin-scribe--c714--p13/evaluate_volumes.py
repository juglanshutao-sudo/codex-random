"""Reproduce a post-hoc leave-one-volume-out transfer audit from the bundled corpus."""
import argparse
import json
from pathlib import Path
import tempfile

from scribe import ROLES, corpus, csv_bytes, encode, features, score, summary, train


def audit(root, output):
    pages, images, entries = corpus(root)
    volumes = {r["page"]: r["volume"] for r in json.loads((root/"sources.json").read_bytes())}
    output.mkdir(exist_ok=False)
    all_folds, raw = [], []
    for volume in sorted(set(volumes.values())):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            mapping = []
            for page in pages.values():
                name=page["page"]
                image=page["image"]
                dest=workspace/image
                dest.parent.mkdir(exist_ok=True,parents=True)
                dest.write_bytes((root/image).read_bytes())
                mapping.append(dict(page=name,split="holdout" if volumes[name]==volume else "train",image=image))
            (workspace/"pages.csv").write_bytes(csv_bytes(("page","split","image"),mapping))
            (workspace/"regions.csv").write_bytes((root/"regions.csv").read_bytes())
            train(workspace,workspace/"model.json")
            model=json.loads((workspace/"model.json").read_bytes())
        fold=[]
        for r in entries:
            if volumes[r["page"]]!=volume:
                continue
            vector=features(images[r["page"]],r)
            p=score(model,vector)
            prediction=ROLES[int(p>=.5)]
            fold.append(dict(volume=volume,page=r["page"],id=r["id"],truth=r["label"],
                             prediction=prediction,support=max(p,1-p),
                             width_rule="margin" if vector[0]<.25 else "body"))
        truth=[r["truth"] for r in fold]
        result=dict(volume=volume,n=len(fold),learned=summary(truth,[r["prediction"] for r in fold]),
                    width_rule=summary(truth,[r["width_rule"] for r in fold]),
                    high_support_errors=sum(r["support"]>=.8 and r["truth"]!=r["prediction"] for r in fold))
        all_folds.append(result)
        raw.extend(fold)
        print(f"{volume}: {len(fold)} lines, learned {result['learned']['macro_f1']:.6f}, width {result['width_rule']['macro_f1']:.6f}, high-support errors {result['high_support_errors']}")
    (output/"summary.json").write_bytes(encode(all_folds))
    (output/"predictions.csv").write_bytes(csv_bytes(list(raw[0]),raw))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    audit(args.corpus,args.output)
