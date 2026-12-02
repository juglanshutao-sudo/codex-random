"""V0 feasibility: can a transparent linear decision score rank steel faults?"""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score

archive = Path(__file__).parent / "data" / "uci-steel.zip"
with ZipFile(archive) as z:
    table = np.loadtxt(BytesIO(z.read("Faults.NNA")))
x, y = table[:, :27], table[:, 27:].argmax(axis=1)
# Use only the final design's fitting subset. The actual test rows stay unseen.
work, _ = train_test_split(np.arange(len(y)), test_size=.2, stratify=y, random_state=1601)
work, _ = train_test_split(work, test_size=.125, stratify=y[work], random_state=1602)
fit, _ = train_test_split(work, test_size=3/14, stratify=y[work], random_state=1603)
a, b = train_test_split(fit, test_size=.25, stratify=y[fit], random_state=27)
scaler = StandardScaler().fit(x[a])
model = LogisticRegression(max_iter=1000).fit(scaler.transform(x[a]), y[a])
scores = model.decision_function(scaler.transform(x[b]))
print("fit", len(a), "probe", len(b), "macro_f1", round(f1_score(y[b], scores.argmax(axis=1), average="macro"), 4))
i, j = np.argsort(scores[0])[-2:][::-1]
margin = (model.coef_[i]-model.coef_[j]) @ scaler.transform(x[b[:1]])[0] + model.intercept_[i]-model.intercept_[j]
print("margin reconstruction error", abs(scores[0,i]-scores[0,j]-margin))
