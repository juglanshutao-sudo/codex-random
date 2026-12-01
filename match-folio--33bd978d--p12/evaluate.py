"""Rebuild the model and compare assignments with independently generated held-out truth."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from folio import candidates, dump, initialize, connect, context
from linkage import fit, ledger, norm, parse_csv


def metrics(picks, gold):
    tp = len(picks & gold)
    fp, fn = len(picks-gold), len(gold-picks)
    return dict(tp=tp,fp=fp,fn=fn, precision=round(tp/(tp+fp),4) if picks else 0,
                recall=round(tp/len(gold),4), f1=round(2*tp/(2*tp+fp+fn),4))


def evaluate(data):
    m = fit(data/"train_L.csv",data/"train_R.csv",data/"labels.csv")
    with TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp/"model.json").write_text(dump(m))
        initialize(tmp/"model.json",data/"heldout_L.csv",data/"heldout_R.csv",tmp/"case",.5,.02,.75)
        with connect(tmp/"case") as db:
            rows = list(candidates(*context(db)))
        db.close()
    truth,_ = parse_csv(data/"gold.csv",("left_id","right_id"))
    gold = {(r["left_id"],r["right_id"]) for r in truth}
    left,_ = ledger(data/"heldout_L.csv")
    right,_ = ledger(data/"heldout_R.csv")
    def by_key(records):
        buckets = {}
        for rec in records.values():
            key = norm(rec["name"]), rec["year"]
            if all(key):
                buckets.setdefault(key,[]).append(rec["id"])
        return buckets
    l, r = by_key(left), by_key(right)
    baseline = {(ids[0],r[key][0]) for key,ids in l.items() if len(ids)==1 and len(r.get(key,[]))==1}
    suggest = {(r["left_id"],r["right_id"]) for r in rows if r["suggested"]=="yes"}
    queued = {(r["left_id"],r["right_id"]) for r in rows}
    return dict(heldout_left=len(left),heldout_right=len(right),gold_pairs=len(gold),
                exact_unique_name_year=metrics(baseline,gold),trained_assignment=metrics(suggest,gold),
                candidate_rows=len(rows), gold_in_queue=len(queued & gold),
                conflict_rows=sum(r["conflict"]=="yes" for r in rows))


if __name__=="__main__":
    print(json.dumps(evaluate(Path(__file__).resolve().parent/"data"),indent=2))
