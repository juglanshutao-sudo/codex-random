"""Rebuild the offline field guide from the original sklearn dataset."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import rotate, shift
from scipy.optimize import minimize_scalar
from scipy.special import log_softmax, softmax
from scipy.spatial.distance import cdist
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent
SEED = 3612


def dump(name, obj):
    (ROOT / name).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def split(y):
    def hold(ids, size):
        return train_test_split(ids, test_size=size, random_state=SEED, stratify=y[ids])

    dev, test = hold(np.arange(len(y)), 0.2)
    train, calibration = hold(dev, 0.25)
    temp, rule = hold(calibration, 0.5)
    return {key: np.sort(ids) for key, ids in
            [('train', train), ('temperature', temp), ('rule', rule), ('test', test)]}


def base(x, y, train):
    return LogisticRegression(C=2, max_iter=500, tol=1e-7).fit(x[train], y[train])


def measures(y, pred, keep):
    correct = pred == y
    accepted = int(keep.sum())
    return dict(n=len(y), accepted=accepted, rejected=len(y)-accepted,
                wrong=int((~correct).sum()), accepted_wrong=int((~correct & keep).sum()),
                accuracy=float(correct.mean()), coverage=accepted/len(y),
                selective_error=float((~correct)[keep].mean()) if accepted else None)


def run_spike(x, y, ids):
    fit, validation = train_test_split(ids['train'], test_size=0.22, random_state=7,
                                       stratify=y[ids['train']])
    model = base(x, y, fit)
    proba = model.predict_proba(x[validation])
    nearest = np.argmin(cdist(x[validation], x[fit]), axis=1)
    dump('evidence/v0.json', dict(fit=len(fit), validation=len(validation),
        source='train partition only, no final test indices', seed=7,
        prototype_rule='unscaled maximum probability >= 0.70',
        **measures(y[validation], proba.argmax(1), proba.max(1) >= .70),
        nearest_correct=int((y[fit[nearest]] == y[validation]).sum())))


def transform(x, kind):
    frames = x.reshape(-1, 8, 8)
    if kind == 'clean':
        return x.copy()
    if kind in ['rotate +15°', 'rotate −15°']:
        angle = 15 if '+' in kind else -15
        out = [rotate(im, angle, reshape=False, order=1, mode='grid-constant') for im in frames]
    else:
        delta = (0, 1) if kind == 'right 1 px' else (1, 0)
        out = [shift(im, delta, order=0, mode='constant') for im in frames]
    return np.asarray(out).reshape(-1, 64)


def learn(x, y, ids):
    train, temp, rule, test = (ids[k] for k in ['train', 'temperature', 'rule', 'test'])
    model = base(x, y, train)
    logits = model.decision_function(x[temp])
    def loss(t):
        return -log_softmax(logits/t, axis=1)[np.arange(len(temp)), y[temp]].mean()
    temperature = float(minimize_scalar(loss, bounds=(.05, 10), method='bounded').x)
    def score(rows):
        return softmax(model.decision_function(rows)/temperature, axis=1)
    cutoff = float(np.quantile(score(x[rule]).max(1), .10))
    radius = float(np.quantile(cdist(x[rule], x[train]).min(1), .99))
    # A common distance rule gives both models the identical accepted samples.
    rule_distances = cdist(x[rule], x[train]).min(1)
    cutsets = {str(q):float(np.quantile(rule_distances, q/100)) for q in (50, 75, 90, 99)}
    cutsets['all'] = None
    paired_metrics, paired_rows = {}, []
    cases, metrics, rows_out = [], {}, []
    for kind in ['clean', 'rotate +15°', 'rotate −15°', 'right 1 px', 'down 1 px']:
        query = transform(x[test], kind)
        prob = score(query)
        dist = cdist(query, x[train])
        near = dist.argmin(1)
        pred = prob.argmax(1)
        conf = prob.max(1)
        keep = (conf >= cutoff) & (dist.min(1) <= radius)
        metric = measures(y[test], pred, keep)
        metric['one_nn_wrong'] = int((y[train[near]] != y[test]).sum())
        metrics[kind] = metric
        nn = y[train[near]]
        nearest = dist.min(1)
        paired_metrics[kind] = {}
        for key, limit in cutsets.items():
            mask = np.ones(len(test), dtype=bool) if limit is None else nearest <= limit
            lw, nw = pred != y[test], nn != y[test]
            paired_metrics[kind][key] = dict(
                n=len(test), answered=int(mask.sum()),
                linear_wrong=int((lw & mask).sum()), nn_wrong=int((nw & mask).sum()),
                linear_only_correct=int((~lw & nw & mask).sum()),
                nn_only_correct=int((lw & ~nw & mask).sum()),
                both_wrong=int((lw & nw & mask).sum()))
        for i, source in enumerate(test):
            paired_rows.append([kind, int(source), int(y[source]), int(pred[i]), int(nn[i]),
                                int(train[near[i]]), float(nearest[i]), float(conf[i]), bool(keep[i])])
        for i, source in enumerate(test):
            rows_out.append([kind, int(source), int(y[source]), int(pred[i]),
                             float(conf[i]), int(train[near[i]]), float(dist[i, near[i]]), bool(keep[i])])
        if kind == 'clean':
            for title, filt in [('Correct · accepted', keep & (pred == y[test])),
                                ('Wrong · accepted', keep & (pred != y[test])),
                                ('Low evidence · held', ~keep)]:
                hits = np.flatnonzero(filt)
                if hits.size:
                    i = hits[0]
                    cases.append(dict(name=title, kind=kind, id=int(test[i]), truth=int(y[test[i]]),
                                      pixels=query[i].tolist()))
            raw = model.predict_proba(query)
            metrics[kind]['test_nll_raw'] = float(-np.log(raw[np.arange(len(test)), y[test]]).mean())
            metrics[kind]['test_nll_calibrated'] = float(-np.log(prob[np.arange(len(test)), y[test]]).mean())
        else:
            misses = np.flatnonzero(pred != y[test])
            if len(misses):
                i = misses[0]
                cases.append(dict(name=kind, kind=kind, id=int(test[i]), truth=int(y[test[i]]),
                                  pixels=query[i].tolist()))
    params = dict(weights=model.coef_.tolist(), bias=model.intercept_.tolist(), temp=temperature,
                  cutoff=cutoff, radius=radius, trainIds=train.tolist(), labels=y[train].tolist(),
                  trainPixels=np.rint(16*x[train]).astype(int).tolist(), cases=cases, metrics=metrics)
    (ROOT/'web/model.js').write_text('window.INK = ' + json.dumps(params, separators=(',', ':')) + ';\n')
    for item in cases[:3]:
        frame = np.rint(255*np.array(item['pixels']).reshape(8,8)).astype('uint8')
        Image.fromarray(frame).save(ROOT/'examples'/f"digit-{item['id']}.png")
    dump('evidence/metrics.json', dict(seed=SEED, calibration=dict(temp=temperature, cutoff=cutoff,
         distance_limit=radius), splits={k: len(v) for k,v in ids.items()}, metrics=metrics))
    dump('evidence/splits.json', {k:v.tolist() for k,v in ids.items()})
    import csv
    with (ROOT/'evidence/test-predictions.csv').open('w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['condition','id','truth','guess','confidence','neighbor_train_id','distance','accepted'])
        writer.writerows(rows_out)
    current = ROOT/'evidence/v3'
    current.mkdir(parents=True, exist_ok=True)
    comparison = dict(limits=cutsets, results=paired_metrics,
                      originals={str(int(case['id'])):x[case['id']].tolist() for case in cases})
    # First disagreement in source-ID order makes a reproducible teaching case.
    disagreement = next(r for r in paired_rows if r[0]=='clean' and r[3]!=r[4])
    source = disagreement[1]
    comparison['extra'] = dict(id=source, truth=int(y[source]), name='Models disagree', kind='clean')
    comparison['originals'][str(source)] = x[source].tolist()
    (ROOT/'web/comparison.js').write_text('window.COMPARE = ' + json.dumps(comparison,separators=(',', ':')) + ';\n')
    dump('evidence/v3/paired-metrics.json', dict(limits=cutsets, results=paired_metrics))
    with (current/'paired-predictions.csv').open('w',newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['condition','id','truth','linear_guess','nn_guess','nearest_train_id',
                         'distance','linear_score','linear_default_accept'])
        writer.writerows(paired_rows)



if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--spike', action='store_true')
    args = parser.parse_args()
    ds = load_digits()
    x, y = ds.data / 16, ds.target
    ids = split(y)
    assert len(np.unique(np.concatenate(list(ids.values())))) == len(y)
    pixels = {key:{hashlib.sha256(ds.data[i].tobytes()).digest() for i in group}
              for key, group in ids.items()}
    assert all(pixels[a].isdisjoint(pixels[b]) for a in pixels for b in pixels if a != b)
    if args.spike:
        run_spike(x, y, ids)
    else:
        learn(x, y, ids)
