"""Offline data adapter, reproducible training, and holdout evaluation."""
import numpy as np
from sklearn.datasets import load_wine
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from boundary import FEATURES


def data():
    wine = load_wine()
    if list(FEATURES) != wine.feature_names or wine.data.shape != (178, 13):
        raise ValueError("Wine 数据版本/列顺序与训练协议不符")
    return wine.data, wine.target + 1


def fit():
    x, labels = data()
    train, held = train_test_split(np.arange(len(labels)), test_size=.25,
                                   stratify=labels, random_state=23)
    scaler = StandardScaler().fit(x[train])
    clf = LogisticRegression(C=1, max_iter=1000, tol=1e-9).fit(scaler.transform(x[train]), labels[train])
    pred = clf.predict(scaler.transform(x[held]))
    majority = int(np.bincount(labels[train]).argmax())
    state = dict(format="wine-linear-1", features=list(FEATURES), classes=clf.classes_.tolist(),
                 mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(),
                 weights=clf.coef_.tolist(), bias=clf.intercept_.tolist(),
                 low=x[train].min(axis=0).tolist(), high=x[train].max(axis=0).tolist(),
                 dataset="UCI Wine / 10.24432/C5PC7J",
                 split=dict(seed=23, train_rows=sorted((train+1).tolist()),
                            holdout_rows=sorted((held+1).tolist())))
    metrics = dict(train=len(train), holdout=len(held), correct=int(sum(pred==labels[held])),
                   accuracy=float(np.mean(pred==labels[held])), majority_class=majority,
                   majority_accuracy=float(np.mean(labels[held]==majority)),
                   confusion_true_by_pred=confusion_matrix(labels[held], pred, labels=[1,2,3]).tolist())
    return state, metrics
