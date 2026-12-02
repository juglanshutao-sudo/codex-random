#!/usr/bin/env python3
"""Standalone verifier. Requires only this file, two JSON files and Python 3.10+."""
import argparse
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import re
import sys

ZERO = (Q(0), Q(0))


def require(test, message):
    if not test:
        raise ValueError(message)


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def read_json(path):
    with Path(path).open('rb') as stream:
        blob = stream.read(16 * 1024 * 1024 + 1)
    require(len(blob) <= 16 * 1024 * 1024, "file exceeds 16 MiB")
    return json.loads(blob, object_pairs_hook=unique_pairs)


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True).encode()).hexdigest()


def array(obj, size=None):
    require(type(obj) is list and (size is None or len(obj) == size),
            f"expected array of length {size}" if size is not None else "expected array")
    return obj


def fields(obj, names):
    require(type(obj) is dict and obj.keys() == set(names.split()), f"expected fields {names}")


def number(x):
    require(type(x) is int or (type(x) is str and len(x) <= 16000 and
            re.fullmatch(r'[+-]?(?:[0-9]+(?:/[0-9]+|\.[0-9]+)?)', x)),
            "use an integer or a quoted rational/decimal")
    return Q(x)


def vector(values, n):
    return [number(x) for x in array(values, n)]


def decode(data):
    fields(data, "schema variables equations candidates")
    require(data['schema'] == 'rootbox.system.v1', 'unsupported system schema')
    names = array(data['variables'])
    n = len(names)
    require(n in (2, 3) and all(type(s) is str and s for s in names)
            and len(set(names)) == n, "need 2 or 3 different variable names")
    system = []
    for terms in array(data['equations'], n):
        array(terms)
        require(len(terms) <= 512, 'more than 512 terms per equation')
        poly = {}
        for term in terms:
            array(term, n + 1)
            exps = tuple(term[1:])
            require(all(type(d) is int and d >= 0 for d in exps) and sum(exps) <= 12,
                    "exponents must be nonnegative integers of total degree <= 12")
            coef = number(term[0])
            poly[exps] = poly.get(exps, Q(0)) + coef
        system.append({powers: c for powers, c in poly.items() if c})
    seeds = {}
    candidates = array(data['candidates'])
    require(1 <= len(candidates) <= 512, 'need 1 to 512 candidates')
    for item in candidates:
        fields(item, "label point neighborhood" if type(item) is dict and "neighborhood" in item else "label point")
        label = item['label']
        require(type(label) is str and label and label not in seeds, "need unique nonempty labels")
        neighborhood = number(item.get('neighborhood', '1/4'))
        require(neighborhood > 0, 'neighborhood must be positive')
        seeds[label] = (vector(item['point'], n), neighborhood)
    return system, seeds


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def multiply(a, b):
    corners = [i*j for i in a for j in b]
    return min(corners), max(corners)


def power(v, degree):
    if not degree:
        return (Q(1), Q(1))
    left, right = v[0]**degree, v[1]**degree
    if degree % 2 == 0 and v[0] <= 0 <= v[1]:
        return Q(0), max(left, right)
    return min(left, right), max(left, right)


def enclose(poly, box, derivative=None):
    value = ZERO
    for exps, coeff in poly.items():
        if derivative is not None:
            coeff *= exps[derivative]
        if not coeff:
            continue
        term = (coeff, coeff)
        for j, exponent in enumerate(exps):
            term = multiply(term, power(box[j], exponent - (j == derivative)))
        value = add(value, term)
    return value


def scaled_sum(weights, intervals):
    result = ZERO
    for c, ab in zip(weights, intervals):
        result = add(result, multiply((c, c), ab))
    return result


def det(matrix):
    if len(matrix) == 1:
        return matrix[0][0]
    return sum((-1)**j * a * det([r[:j] + r[j+1:] for r in matrix[1:]])
               for j, a in enumerate(matrix[0]))


def preconditioned_system(matrix, system):
    """Form AF symbolically, allowing shared monomials to cancel exactly."""
    result = []
    for row in matrix:
        terms = {}
        for weight, poly in zip(row, system):
            for powers, coeff in poly.items():
                terms[powers] = terms.get(powers, Q(0)) + weight * coeff
        result.append({exps: coeff for exps, coeff in terms.items() if coeff})
    return result


def derive(system, w):
    """Mean-value bound on G(c+h), in the radius-weighted infinity norm."""
    n = len(system)
    has_form = type(w) is dict and 'form' in w
    fields(w, 'center radius preconditioner form' if has_form else 'center radius preconditioner')
    form = w.get('form', 'direct')
    require(form in ('direct','combined'), 'unknown interval form')
    c = vector(w['center'], n)
    r = vector(w['radius'], n)
    require(all(v > 0 for v in r), "radii must be strictly positive")
    a = [vector(row, n) for row in array(w['preconditioner'], n)]
    require(det(a) != 0, 'singular preconditioner')
    box = [(x-v, x+v) for x, v in zip(c, r)]
    fixed = [(x, x) for x in c]
    residual = [enclose(p, fixed)[0] for p in system]
    if form == 'combined':
        jac = [[enclose(p, box, j) for j in range(n)]
               for p in preconditioned_system(a, system)]
    else:
        raw = [[enclose(p, box, j) for j in range(n)] for p in system]
        jac = [[scaled_sum(row, [v[j] for v in raw]) for j in range(n)] for row in a]
    image, margins, rows = [], [], []
    for i, row in enumerate(a):
        newton = c[i] - sum(v*z for v, z in zip(row, residual))
        spread = Q(0)
        for j in range(n):
            low, high = jac[i][j]
            identity = int(i == j)
            spread += max(abs(identity-high), abs(identity-low)) * r[j]
        rows.append(spread / r[i])
        image.append([str(newton - spread), str(newton + spread)])
        margins.append(r[i] - abs(newton - c[i]) - spread)
    bounds = {'q': str(max(rows)), 'margin': list(map(str, margins)), 'image': image}
    return bounds, box


def separated(a, b):
    return any(hi < lo2 or hi2 < lo for (lo, hi), (lo2, hi2) in zip(a, b))


def replay(data, report):
    system, seeds = decode(data)
    fields(report, 'schema system_sha256 records')
    require(report['schema'] == 'rootbox.proof.v1', 'unsupported proof schema')
    require(report['system_sha256'] == fingerprint(data), 'input fingerprint mismatch')
    proved, unproved = [], []
    for label, item in zip(seeds, array(report['records'], len(seeds))):
        require(type(item) is dict and item.get('label') == label, "missing or reordered candidate")
        if item.get('status') == 'inconclusive':
            fields(item, 'label status reason')
            require(type(item['reason']) is str, 'expected diagnostic string')
            unproved.append(label)
            continue
        fields(item, 'label status witness bounds')
        require(item['status'] == 'certified', 'unknown record status')
        b, box = derive(system, item['witness'])
        require(b == item['bounds'], f'{label}: stored bounds differ from exact replay')
        require(number(b['q']) < 1, f'{label}: contraction failed')
        require(all(number(m) > 0 for m in b['margin']), f'{label}: strict inclusion failed')
        seed, distance = seeds[label]
        require(all(x-distance <= low and high <= x+distance
                    for x, (low, high) in zip(seed, box)), f'{label}: outside seed neighborhood')
        proved.append((label, box))
    representatives, overlaps = [], []
    for i, (label, box) in enumerate(proved):
        overlaps.extend([other, label] for other, prior in proved[:i] if not separated(prior, box))
        if all(separated(box, prior) for _, prior in representatives):
            representatives.append((label, box))
    return {'verified_boxes': len(proved), 'distinct_lower_bound': len(representatives),
            'disjoint_witnesses': [label for label, _ in representatives],
            'overlapping_pairs': overlaps, 'inconclusive': unproved}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('system')
    parser.add_argument('proof')
    args = parser.parse_args()
    try:
        print(json.dumps(replay(read_json(args.system), read_json(args.proof)), indent=2))
    except (ValueError, ZeroDivisionError, OSError, RecursionError) as exc:
        parser.exit(2, f'replay rejected: {exc}\n')


if __name__ == '__main__':
    main()
