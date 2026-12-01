"""Read-only dataset audit and a train-only CPU smoke check."""
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier

archive = Path(sys.argv[1])
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
assert digest == '1e02bea023613c2b11c9492f6f34caf975420455934f3527d270cee9a1f03b64'
report = {'source_sha256': digest}
records = {}
writer_sets = {}
with zipfile.ZipFile(archive) as data:
    for split, expected in [('tra', 7494), ('tes', 3498)]:
        rows = np.loadtxt(io.BytesIO(data.read('pendigits.' + split)), delimiter=',', dtype=int)
        assert rows.shape == (expected, 17)
        assert 0 <= rows[:, :-1].min() <= rows[:, :-1].max() <= 100
        raw = subprocess.run(['gzip', '-dc'], input=data.read(f'pendigits-orig.{split}.Z'), capture_output=True, check=True).stdout
        comments = np.array([tuple(map(int,line)) for line in re.findall(rb'^\.COMMENT\s+(\d+)\s+(\d+)\s+(\d+)\s*$',raw, re.M)])
        segments = np.array([int(label) for label in re.findall(rb'^\.SEGMENT[^\n]+?"(\d)"',raw,re.M)])
        assert np.array_equal(rows[:, -1], segments)
        assert np.array_equal(segments, comments[:, 0])
        writer_sets[split] = set(comments[:, 1].tolist())
        records[split] = rows
        report[split] = {'shape': list(rows.shape), 'class_counts': np.bincount(rows[:, -1]).tolist(),
                         'raw_normalized_label_agreement': True, 'coordinate_minmax': [int(rows[:,:-1].min()),int(rows[:,:-1].max())],
                         'writer_field_distinct': len(writer_sets[split]), 'writer_field_ids': sorted(writer_sets[split]),
                         'writer_index_pairs_unique': int(np.unique(comments[:, 1:], axis=0).shape[0])}
report['writer_field_id_overlap'] = sorted(writer_sets['tra'] & writer_sets['tes'])
report['shared_coordinate_rows'] = len(set(map(tuple,records['tra'][:,:-1].tolist())) & set(map(tuple,records['tes'][:,:-1].tolist())))
points = records['tra'][:640, :-1].reshape(-1, 8, 2).astype(float)
target = records['tra'][:640, -1]
rng = np.random.default_rng(4107)
def insert_gap(x, size):
    n = len(x)
    gap = rng.integers(1, 8 - size, size=n)
    out = x.copy()
    mask = np.zeros((n,8), dtype=bool)
    for i in range(size):
        mask[np.arange(n), gap+i] = True
        frac = (i+1) / (size+1)
        out[np.arange(n),gap+i] = (1-frac)*x[np.arange(n),gap-1] + frac*x[np.arange(n),gap+size]
    assert (mask.sum(axis=1)==size).all()
    assert (~mask[:,[0,-1]]).all() and np.array_equal(x[~mask],out[~mask])
    return np.column_stack([out.reshape(n,16),mask])
clean = np.column_stack([points.reshape(-1,16), np.zeros((len(points),8))])
single = insert_gap(points,1)
double = insert_gap(points,2)
train, test = slice(0,512),slice(512,640)
pred = {}
for model, other in [('clean',clean), ('augmented',single)]:
    est = ExtraTreesClassifier(n_estimators=12, random_state=17, n_jobs=1)
    est.fit(np.vstack([clean[train],other[train]]), np.tile(target[train],2))
    pred[model] = {k:int(sum(est.predict(v[test])==target[test])) for k,v in [('complete',clean),('single',single),('double',double)]}
report['smoke'] = {'data': 'official training rows 1..512 fit, 513..640 smoke, no official test predictions', 'correct_out_of_128': pred,'mask_sizes':[1,2]}
print(json.dumps(report,ensure_ascii=False,indent=2))
