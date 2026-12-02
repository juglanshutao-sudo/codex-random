"""Portable isolation scoring, path tracing and training for Shift Isolator."""
import csv
import hashlib
import json
import math
import os
import statistics
import struct
import tempfile
from pathlib import Path


def canonical(value):
    return json.dumps(value, allow_nan=False, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def separate_files(output, *inputs):
    target = Path(output)
    for source in filter(None, inputs):
        other = Path(source)
        if target.resolve() == other.resolve() or (target.exists() and other.exists() and target.samefile(other)):
            raise ValueError(f'output overlaps input: {source}')


def database_files(path):
    base = Path(path).resolve()
    return [base, *(Path(str(base) + suffix) for suffix in ('-journal', '-wal', '-shm'))]


def atomic(path, content):
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = tmp.name
        try:
            tmp.write(content)
            tmp.flush()
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)


def save_json(path, value):
    atomic(path, canonical(value) + b'\n')


def finite(x):
    n = float(x)
    if not math.isfinite(n):
        raise ValueError('value must be finite')
    return n


def single(value):
    try:
        n = struct.unpack('f', struct.pack('f', value))[0]
    except OverflowError as err:
        raise ValueError('value exceeds float32 sensor range') from err
    if not math.isfinite(n):
        raise ValueError('value exceeds float32 sensor range')
    return n


def read_rows(path, features):
    with Path(path).open(newline='', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames or []
        if len(set(columns)) != len(columns) or not {'cycle', *features} <= set(columns):
            raise ValueError('missing or duplicate CSV columns')
        last = 0
        rows = []
        for item in reader:
            try:
                cycle = int(item['cycle'])
                if None in item or None in item.values() or cycle <= last:
                    raise ValueError('expected full row and strictly increasing positive cycle')
                label = item.get('label', '')
                if label not in ('', '0', '1'):
                    raise ValueError('label must be blank, 0 or 1')
                values = [finite(item[f]) for f in features]
                for v in values:
                    single(v)
                rows.append((cycle, label, values, item))
                last = cycle
            except (ValueError, TypeError) as err:
                raise ValueError(f'CSV line {reader.line_num}: {err}') from err
    if not rows:
        raise ValueError('empty cycle table')
    return rows


def expected(n):
    if n <= 2:
        return float(n - 1)
    # scikit-learn uses the logarithmic harmonic-number approximation.
    return 2 * (math.log(n - 1) + 0.5772156649015329) - 2 * (n - 1) / n


def walk(nodes, x, trace=False):
    idx = depth = 0
    steps = []
    while len(nodes[idx]) == 4:
        f, cut, left, right = nodes[idx]
        child = left if x[f] <= cut else right
        if trace:
            steps.append({'node': idx, 'feature_index': f, 'value_f32': x[f], 'threshold': cut,
                          'relation': '<=' if child == left else '>', 'child': child})
        idx = child
        depth += 1
    size = nodes[idx][0]
    correction = expected(size)
    return depth + correction, {'splits': steps, 'leaf': idx, 'depth': depth,
                                'size': size, 'correction': correction}


def score(m, values):
    x = [single(v) for v in values]
    lengths = [walk(nodes, x)[0] for nodes in m['trees']]
    normalized = statistics.fmean(lengths) / expected(m['sample'])
    mad = max((abs(v - center) / scale for v, (center, scale) in zip(values, m['mad']) if scale), default=0.0)
    return 2 ** -normalized, mad


def quantile(scores, q):
    ordered = sorted(scores)
    return ordered[math.ceil(len(ordered) * q) - 1]


def fit(rows, features, train_end, cal_end, tree_count, sample, seed, q):
    import sklearn
    from sklearn.ensemble import IsolationForest
    if not (0 < train_end < cal_end and 0 < q < 1 and tree_count >= 1 and sample >= 2):
        raise ValueError('require ordered positive cutoffs, quantile in (0,1), trees >=1, sample >=2')
    train = [(i, x) for i, label, x, _ in rows if i <= train_end and label == '0']
    cal = [(i, x) for i, label, x, _ in rows if train_end < i <= cal_end and label == '0']
    if len(train) < sample or len(cal) < 2:
        raise ValueError('insufficient labeled reference rows in training or calibration')
    matrix = [x for _, x in train]
    ref = IsolationForest(n_estimators=tree_count, max_samples=sample, random_state=seed,
                          bootstrap=False, n_jobs=1).fit(matrix)
    trees = []
    for estimator in ref.estimators_:
        t = estimator.tree_
        trees.append([[int(t.n_node_samples[i])] if t.children_left[i] == -1 else
                      [int(t.feature[i]), float(t.threshold[i]), int(t.children_left[i]), int(t.children_right[i])]
                      for i in range(t.node_count)])
    mad = []
    mad_kind = []
    for col in zip(*matrix):
        center = statistics.median(col)
        raw = statistics.median(abs(v - center) for v in col)
        scale, kind = 1.4826 * raw, 'MAD'
        if not scale:
            q1, _, q3 = statistics.quantiles(col, n=4, method='inclusive')
            scale, kind = (q3 - q1) / 1.349, 'IQR'
        if not scale:
            scale, kind = max(col) - min(col), 'range'
        mad.append([center, scale])
        mad_kind.append(kind if scale else 'constant: omitted')
    m = dict(schema=1, features=features, sample=sample, seed=seed, trees=trees, mad=mad, mad_kind=mad_kind,
             train_end=train_end, cal_end=cal_end, quantile=q, estimator='sklearn '+sklearn.__version__,
             train_ids=[i for i, _ in train], calibration_ids=[i for i, _ in cal],
             train_digest=digest(train), calibration_digest=digest(cal))
    scores = [score(m, x) for _, x in cal]
    m['thresholds'] = [quantile(values, q) for values in zip(*scores)]
    return m, ref


def read_model(path):
    doc = json.loads(Path(path).read_bytes())
    m = doc['model']
    if doc['sha256'] != digest(m) or m['schema'] != 1:
        raise ValueError('model integrity or schema mismatch')
    return m, doc['sha256']


def compare(m, first, second, tree_indices):
    result = []
    for idx in tree_indices:
        if not 0 <= idx < len(m['trees']):
            raise ValueError('tree index outside model')
        t = m['trees'][idx]
        a, b = [walk(t, [single(v) for v in row[2]], True) for row in (first, second)]
        fork = next((u['node'] for u,v in zip(a[1]['splits'], b[1]['splits']) if u['child'] != v['child']), None)
        result.append({'tree': idx, 'first_divergence': fork, 'left': a[1], 'right': b[1],
                       'corrected_length_left': a[0], 'corrected_length_right': b[0], 'delta': a[0] - b[0]})
    return {'features': m['features'], 'left_cycle': first[0], 'right_cycle': second[0],
            'left_score': score(m, first[2])[0], 'right_score': score(m, second[2])[0], 'trees': result}
