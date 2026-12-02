"""Offline acoustic classifier and exemplar retrieval. No serialized executable model."""
import csv
import hashlib
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.preprocessing import StandardScaler

from acoustics import NAMES

BASE = Path(__file__).resolve().parent
KNOWN = ("carpet","ceramic","metal","wood")
FEATURES = BASE / "data/hits.csv"


def corpus():
    with FEATURES.open(newline="") as src:
        return [dict(id=r["id"], recording=r["recording"], group=r["group"], label=r["label"],
                     seconds=float(r["seconds"]), anchor=float(r["anchor"]), v=[float(r[k]) for k in NAMES])
                for r in csv.DictReader(src)]


def train(rows):
    x = np.array([r["v"] for r in rows])
    y = [r["label"] for r in rows]
    # Every material / recording pair contributes equally within its class.
    groups = Counter((r["label"],r["recording"]) for r in rows)
    per_class = Counter(label for label,_ in groups)
    weights = [1/(per_class[r["label"]]*groups[r["label"],r["recording"]]) for r in rows]
    model = ExtraTreesClassifier(n_estimators=112,min_samples_leaf=2,max_features=.65,random_state=41,n_jobs=1)
    model.fit(x,y,sample_weight=weights)
    scale = StandardScaler().fit(x)
    return model,scale,scale.transform(x)


def classify(fit, rows, query):
    model,scale,bank = fit
    query = np.atleast_2d(query)
    probabilities = model.predict_proba(query)
    normalized = scale.transform(query)
    distances = cdist(normalized, bank)/np.sqrt(bank.shape[1])
    order = np.argsort(-probabilities,axis=1)
    out = []
    for i,(pr,dist) in enumerate(zip(probabilities,distances)):
        best,runner = order[i,:2]
        confidence = float(pr[best])
        margin = float(pr[best]-pr[runner])
        reasons = []
        if confidence < .45:
            reasons.append("low vote share")
        if margin < .10:
            reasons.append("small winning margin")
        closest = []
        seen = set()
        for j in np.argsort(dist):
            r=rows[j]
            if r["recording"] in seen:
                continue
            seen.add(r["recording"])
            closest.append({"id":r["id"],"label":r["label"],"seconds":r["seconds"],"distance":round(float(dist[j]),5)})
            if len(closest)==3:
                break
        winner = str(model.classes_[best])
        out.append({"decision": "unknown" if reasons else winner, "candidate":winner,
                    "votes":{str(c):round(float(p),5) for c,p in zip(model.classes_,pr)},
                    "margin":round(margin,5),"reasons":reasons,"examples":closest})
    return out


def fingerprint(rows):
    h=hashlib.sha256()
    for r in rows:
        h.update(repr((r["id"],r["label"],r["group"],r["v"])).encode())
    return h.hexdigest()[:16]
