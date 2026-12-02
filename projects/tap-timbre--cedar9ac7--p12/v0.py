"""V0: strongest transient envelope baseline, grouped by filming date."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def run(manifest):
    manifest = Path(manifest)
    if manifest.is_dir():
        with (Path(__file__).resolve().parent / "data/sources.csv").open() as stream:
            rows = [dict(material=label, wav=str(manifest / (r["id"]+".wav")), url=r["url"])
                    for r in csv.DictReader(stream) for label in r["page_categories"].split("|")]
    else:
        with manifest.open(encoding="utf8") as stream:
            rows = list(csv.DictReader(stream))
    count = Counter(r["url"] for r in rows)
    features, labels, days = [], [], []
    for row in rows:
        if count[row["url"]] != 1:
            continue
        sr, audio = wavfile.read(row["wav"])
        x = audio.astype(float)
        block = sr // 100
        energies = np.sqrt((x[:len(x) // block * block].reshape(-1, block) ** 2).mean(1))
        i = int(np.argmax(energies))
        ratios = np.pad(energies[i:i + 16], (0, max(0, i + 16 - len(energies)))) / max(energies[i], 1)
        features.append(np.log1p(100 * ratios))
        labels.append(row["material"])
        days.append(Path(row["wav"]).name[:10])
    x, y, g = map(np.array, (features, labels, days))
    result = np.empty_like(y)
    for train, test in StratifiedGroupKFold(5, shuffle=True, random_state=41).split(x, y, g):
        assert not set(g[train]) & set(g[test])
        model = make_pipeline(StandardScaler(), KNeighborsClassifier(5))
        result[test] = model.fit(x[train], y[train]).predict(x[test])
    return {"recordings": len(y), "date_groups": len(set(g)), "excluded_rows": len(rows)-len(y),
            "balanced_accuracy": float(balanced_accuracy_score(y, result)), "correct": int((y == result).sum())}


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1]), indent=2))
