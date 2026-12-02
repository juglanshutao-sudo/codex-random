"""Fit-only ridge regression and independent split-conformal calibration."""
import hashlib
import math
from fractions import Fraction
from statistics import fmean, median, pstdev

FIELDS = ('cylinders', 'displacement', 'horsepower', 'weight',
          'acceleration', 'model_year', 'origin')
TERMS = ('cylinders', 'log_displacement', 'log_horsepower', 'log_weight',
         'acceleration', 'model_year', 'origin_europe', 'origin_japan',
         'horsepower_missing')
RIDGE = 2.0


def load_rows(path):
    rows = []
    for i, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        numbers, separator, quoted_name = line.partition('"')
        tokens = numbers.split()
        if len(tokens) != 8 or not separator or not quoted_name.rstrip().endswith('"'):
            raise ValueError(f'{path}:{i}: expected eight values and a quoted car name')
        try:
            raw = dict(zip(FIELDS, tokens[1:]))
            values = parse_features(raw, text=True)
            target = float(tokens[0])
            if not math.isfinite(target) or target <= 0:
                raise ValueError('mpg must be finite and positive')
        except ValueError as exc:
            raise ValueError(f'{path}:{i}: {exc}') from exc
        rows.append(dict(values, mpg=target, id=i, car_name=quoted_name.rstrip()[:-1]))
    return rows


def parse_features(raw, text=False):
    if not isinstance(raw, dict):
        raise ValueError('features must be a JSON object')
    unknown = set(raw) - set(FIELDS) - {'car_name'}
    if unknown:
        raise ValueError(f'unknown fields: {", ".join(sorted(unknown))}')
    values = {}
    for key in FIELDS:
        item = raw.get(key)
        if key == 'horsepower' and (item is None or item == '?'):
            values[key] = None
            continue
        if item is None or isinstance(item, bool) or (not text and not isinstance(item, (int, float))):
            raise ValueError(f'{key} must be a positive number')
        try:
            x = float(item)
        except (TypeError, ValueError, OverflowError):
            raise ValueError(f'{key} must be a finite number') from None
        if not math.isfinite(x) or x <= 0:
            raise ValueError(f'{key} must be finite and positive')
        if key in ('cylinders', 'model_year', 'origin'):
            if not x.is_integer():
                raise ValueError(f'{key} must be an integer')
            x = int(x)
        if key == 'origin' and x not in (1, 2, 3):
            raise ValueError('origin must be 1 (USA), 2 (Europe), or 3 (Japan)')
        if key == 'model_year':
            if 70 <= x <= 82:
                x += 1900
            if not 1886 <= x <= 2200:
                raise ValueError('use a four-digit model year or original UCI code 70–82')
        values[key] = x
    return values


def split(rows, seed):
    history = [r for r in rows if r['model_year'] < 1980]
    future = [r for r in rows if r['model_year'] >= 1980]
    # Stable pseudo-random ordering independent of labels and runtime hash seeds.
    def key(r):
        return hashlib.sha256(f"{seed}/{r['id']}".encode()).digest()
    history.sort(key=key)
    n = len(history)
    cut1 = 3 * n // 5
    cut2 = 4 * n // 5
    groups = dict(fit=history[:cut1], calibrate=history[cut1:cut2],
                  historical=history[cut2:], future=future)
    if not all(groups.values()):
        raise ValueError('training needs populated fit/calibration/historical and post-1979 groups')
    return groups


def vector(row, hp_median):
    hp = row['horsepower']
    return [row['cylinders'], math.log(row['displacement']),
            math.log(hp if hp is not None else hp_median), math.log(row['weight']),
            row['acceleration'], row['model_year'], float(row['origin'] == 2),
            float(row['origin'] == 3), float(hp is None)]


def solve_spd(matrix, rhs):
    """Solve a positive-definite ridge normal system by Cholesky factorization."""
    n = len(rhs)
    lower = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            remainder = matrix[i][j] - sum(lower[i][k] * lower[j][k] for k in range(j))
            lower[i][j] = math.sqrt(remainder) if i == j else remainder / lower[j][j]
    forward = []
    for i in range(n):
        forward.append((rhs[i] - sum(lower[i][j] * forward[j] for j in range(i))) / lower[i][i])
    beta = [0.0] * n
    for i in reversed(range(n)):
        beta[i] = (forward[i] - sum(lower[j][i] * beta[j] for j in range(i + 1, n))) / lower[i][i]
    return beta


def fit(rows):
    available_hp = [r['horsepower'] for r in rows if r['horsepower'] is not None]
    if not available_hp:
        raise ValueError('at least one fit row must provide horsepower')
    hp_median = median(available_hp)
    xs = [vector(r, hp_median) for r in rows]
    means = [fmean(col) for col in zip(*xs)]
    scales = [pstdev(col) or 1.0 for col in zip(*xs)]
    columns = [[(x - mu) / scale for x in col] for col, mu, scale in zip(zip(*xs), means, scales)]
    y = [r['mpg'] for r in rows]
    intercept = fmean(y)
    def dot(a, b):
        return math.fsum(x * z for x, z in zip(a, b))
    lhs = [[dot(a, b) + RIDGE * (i == j) for j, b in enumerate(columns)] for i, a in enumerate(columns)]
    rhs = [dot(col, [yi - intercept for yi in y]) for col in columns]
    support = {}
    for field in FIELDS:
        vals = [r[field] for r in rows if r[field] is not None]
        support[field] = [min(vals), max(vals)]
    return dict(schema=1, terms=list(TERMS), means=means, scales=scales, beta=solve_spd(lhs, rhs),
                intercept=intercept, horsepower_median=hp_median, ridge=RIDGE,
                support=support, median_mpg=median(y))


def point(model, row):
    xs = vector(row, model['horsepower_median'])
    return model['intercept'] + math.fsum(
        beta * ((x - mu) / sigma)
        for beta, x, mu, sigma in zip(model['beta'], xs, model['means'], model['scales'])
    )


def conformal_radius(scores, coverage):
    q = Fraction(str(coverage))
    if not 0 < q < 1 or not scores:
        raise ValueError('coverage must be between 0 and 1, with nonempty calibration data')
    rank = math.ceil((len(scores) + 1) * q)
    if rank > len(scores):
        raise ValueError(f'{len(scores)} calibration records cannot support finite {float(q):g} coverage')
    return sorted(scores)[rank - 1], rank
