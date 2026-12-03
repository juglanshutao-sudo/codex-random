"""Exact sparse polynomial interpolation over a prime field."""
from math import isqrt

MAX_FIELD = 2**31 - 1
MAX_WIDTH = 65536
MAX_TERMS = 64
MAX_ROWS = 4096


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")
    return value


def factors(number):
    result = []
    divisor = 2
    while divisor * divisor <= number:
        if number % divisor == 0:
            result.append(divisor)
            while number % divisor == 0:
                number //= divisor
        divisor = 3 if divisor == 2 else divisor + 2
    if number > 1:
        result.append(number)
    return result


def model(p, g, degrees, budget):
    integer(p, "p", 2, MAX_FIELD)
    if any(p % d == 0 for d in range(2, isqrt(p) + 1)):
        raise ValueError("p must be prime")
    integer(g, "g", 1, p-1)
    if not isinstance(degrees, list) or len(degrees) != 2:
        raise ValueError("exponents must be [minimum, maximum]")
    lo = integer(degrees[0], "minimum exponent", 0, MAX_FIELD)
    hi = integer(degrees[1], "maximum exponent", lo, MAX_FIELD)
    if hi - lo + 1 > MAX_WIDTH:
        raise ValueError(f"exponent interval exceeds {MAX_WIDTH} entries")
    integer(budget, "max_terms", 0, min(MAX_TERMS, hi-lo+1))
    order = p-1
    for prime in factors(order):
        while order % prime == 0 and pow(g, order//prime, p) == 1:
            order //= prime
    return dict(p=p, g=g, exponents=[lo, hi], max_terms=budget, order=order)


def alias(m):
    lo, hi = m["exponents"]
    if m["max_terms"] and lo + m["order"] <= hi:
        return {"root": pow(m["g"], lo, m["p"]), "exponents": [lo, lo+m["order"]]}


def rows(data, name, p, g, training_x):
    if not isinstance(data, list) or len(data) > MAX_ROWS:
        raise ValueError(f"{name} must be a list with at most {MAX_ROWS} entries")
    seen = set(training_x)
    for k, pair in enumerate(data):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"{name}[{k}] must contain [x, y]")
        x, y = pair
        integer(x, f"{name}[{k}].x", 0, p-1)
        integer(y, f"{name}[{k}].y", 0, p-1)
        if name == "train" and x != pow(g, k, p):
            raise ValueError(f"train[{k}].x must be g^{k} mod p = {pow(g,k,p)}")
        if name == "holdout" and x in seen:
            raise ValueError(f"holdout[{k}].x={x} already occurs in training or holdout")
        seen.add(x)
    return data


def recurrence(values, p):
    """Connection coefficients C[0]=1; s[n]+sum C[i]*s[n-i]=0."""
    size = len(values)+1
    current, previous = [1]+[0]*(size-1), [1]+[0]*(size-1)
    length, shift, last = 0, 1, 1
    for n, value in enumerate(values):
        discrepancy = (value + sum(current[j]*values[n-j] for j in range(1, length+1))) % p
        if discrepancy == 0:
            shift += 1
            continue
        old = current[:]
        multiplier = discrepancy * pow(last, -1, p) % p
        for j in range(size-shift):
            current[j+shift] = (current[j+shift] - multiplier*previous[j]) % p
        if 2 * length <= n:
            length, previous, last, shift = n+1-length, old, discrepancy, 1
        else:
            shift += 1
    return current[:length+1]


def roots_in_interval(characteristic, m):
    p, g = m["p"], m["g"]
    lo, hi = m["exponents"]
    root = pow(g, lo, p)
    matches = []
    for exponent in range(lo, hi+1):
        value = 0
        for coefficient in characteristic:
            value = (value*root + coefficient) % p
        if value == 0:
            matches.append((exponent, root))
        root = root*g % p
    return matches


def amplitudes(roots, values, p):
    """Solve rows 0..s-1 of the power matrix by modular row elimination."""
    size = len(roots)
    matrix = [[pow(r, k, p) for r in roots]+[values[k]] for k in range(size)]
    for col in range(size):
        pivot = next(i for i in range(col, size) if matrix[i][col])
        matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
        inv = pow(matrix[col][col], -1, p)
        matrix[col] = [v*inv % p for v in matrix[col]]
        for i in range(size):
            if i != col:
                scale = matrix[i][col]
                matrix[i] = [(v-scale*w) % p for v,w in zip(matrix[i], matrix[col])]
    return [r[-1] for r in matrix]


def evaluate(terms, point, p):
    return sum(t["coefficient"]*pow(point, t["exponent"], p) for t in terms) % p


def readings(terms, samples, p):
    result = []
    for x, given in samples:
        predicted = evaluate(terms, x, p)
        result.append(dict(x=x, observed=given, predicted=predicted, residual=(given-predicted) % p))
    return result


def parse_sheet(data):
    if not isinstance(data, dict):
        raise ValueError("input must be an object")
    keys = {"p", "g", "exponents", "max_terms", "train", "holdout"}
    if set(data) != keys:
        raise ValueError("expected exactly these fields: " + ", ".join(sorted(keys)))
    m = model(data["p"], data["g"], data["exponents"], data["max_terms"])
    p, g = m["p"], m["g"]
    train = rows(data["train"], "train", p, g, [])
    holdout = rows(data["holdout"], "holdout", p, g, [x for x,_ in train])
    return m, train, holdout


def recover(data):
    m, train, holdout = parse_sheet(data)
    p, budget = m["p"], m["max_terms"]
    first = {}
    for index, (x, y) in enumerate(train):
        if x not in first:
            first[x] = (index, y)
    report = dict(model=m, training_count=len(train), holdout_count=len(holdout),
                  distinct_training_points=len(first), fresh_field_points=p-len(first)-len(holdout))
    for index, (x, y) in enumerate(train):
        prior, original = first[x]
        if original != y:
            return report | dict(status="inconsistent_training", reason="same argument has conflicting values",
                                 conflicting_rows=[prior, index], point=x, observed=[original, y])
    collision = alias(m)
    if collision:
        return report | dict(status="aliased_design", collision=collision)
    if len(train) < 2*budget:
        return report | dict(status="short_training", required=2*budget)
    values = [y for _,y in train]
    characteristic = recurrence(values[:2*budget], p)
    degree = len(characteristic)-1
    report.update(characteristic_desc=characteristic, linear_complexity=degree)
    if degree > budget:
        return report | dict(status="inconsistent_training", reason="recurrence exceeds max_terms")
    roots = roots_in_interval(characteristic, m) if degree else []
    if len(roots) != degree:
        return report | dict(status="inconsistent_training", reason="characteristic lacks distinct allowed roots",
                             allowed_roots=[r for _,r in roots])
    coefficients = amplitudes([r for _,r in roots], values, p)
    terms = [dict(exponent=e, root=r, coefficient=c) for (e,r),c in zip(roots, coefficients)]
    train_check = readings(terms, train, p)
    report.update(terms=terms, train_check=train_check)
    if any(row["residual"] for row in train_check):
        return report | dict(status="inconsistent_training", reason="training replay disagrees",
                             failed_training_rows=[i for i,row in enumerate(train_check) if row["residual"]])
    held_check = readings(terms, holdout, p)
    if any(row["residual"] for row in held_check):
        status = "holdout_mismatch"
    else:
        status = "checked" if holdout else "training_only"
    return report | dict(status=status, holdout_check=held_check)
