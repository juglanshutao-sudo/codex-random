"""V0: can beating the original winner alone yield the wrong class?"""
import json
import numpy as np
from sklearn.datasets import load_wine
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

wine = load_wine()
train, holdout = train_test_split(np.arange(len(wine.target)), test_size=.25, stratify=wine.target, random_state=23)
scaler = StandardScaler().fit(wine.data[train])
model = LogisticRegression(C=1, max_iter=1000, tol=1e-9).fit(scaler.transform(wine.data[train]), wine.target[train])
attempts, failures = 0, []
for row in sorted(holdout):
    z = scaler.transform(wine.data[[row]])[0]
    score = model.decision_function([z])[0]
    winner = int(np.argmax(score))
    for target in range(3):
        if target == winner:
            continue
        for j, name in enumerate(wine.feature_names):
            attempts += 1
            direction = model.coef_[target, j] - model.coef_[winner, j]
            pair = z.copy()
            pair[j] += (score[winner] - score[target] + 1e-5) / direction
            actual = int(model.predict([pair])[0])
            if actual != target:
                failures.append(dict(row=int(row)+1, source=winner+1, target=target+1,
                                     movable=name, pair_predict=actual+1))
print(json.dumps(dict(attempts=attempts, pair_misses=len(failures), first=failures[:4]), indent=2))
