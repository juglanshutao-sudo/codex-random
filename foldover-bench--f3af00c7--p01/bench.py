"""Two-level regular fractions, exact structural diagnostics, and contrast estimates."""
import itertools
import math
import random
from fractions import Fraction


def design(spec):
    free = spec["free"]
    generators = spec["generators"]
    if not isinstance(free, str) or not 1 <= len(free) <= 5 or len(set(free)) != len(free):
        raise ValueError("free must contain 1..5 distinct uppercase letters")
    if not isinstance(generators, dict):
        raise ValueError("generators must be an object such as {\"D\":\"-AB\"}")
    factors = free + "".join(generators)
    if len(factors) > 7 or any(not ('A' <= c <= 'Z') for c in factors):
        raise ValueError("use up to seven uppercase factor letters")
    if len(set(factors)) != len(factors) or any(len(key) != 1 for key in generators):
        raise ValueError("each factor must have a distinct single-letter name")
    rows = [dict(zip(free, x)) for x in itertools.product((-1, 1), repeat=len(free))]
    for key, expression in generators.items():
        if not isinstance(expression, str):
            raise ValueError("generator must be a string")
        term = expression.lstrip("+-") if expression[:1] in ("+", "-") else expression
        if not term or expression not in (term, "+"+term, "-"+term) or len(set(term)) != len(term):
            raise ValueError("use one optional sign and distinct factors")
        if set(term) - rows[0].keys():
            raise ValueError("generator must use previously declared factors")
        sign = -1 if expression.startswith("-") else 1
        for row in rows:
            row[key] = sign * math.prod(row[c] for c in term)
    names = sorted(factors)
    terms = ["1", *names, *("".join(p) for p in itertools.combinations(names, 2))]
    return names, rows, terms


def augment(rows, flip, count=None):
    if not isinstance(flip, str) or set(flip) - rows[0].keys() or len(set(flip)) != len(flip):
        raise ValueError("flip must contain distinct known factor letters")
    count = len(rows) if count is None else count
    if type(count) is not int or not 0 <= count <= len(rows):
        raise ValueError("append must be an integer from zero to the base run count")
    return rows + [{k: -v if k in flip else v for k,v in row.items()} for row in rows[:count]]


def matrix(rows, terms):
    return [[1 if term == "1" else math.prod(row[c] for c in term)
             for term in terms] for row in rows]


def rref(values, width=None):
    """Exact reduced row echelon form. width can restrict pivots for augmented systems."""
    a = [[Fraction(x) for x in row] for row in values]
    pivots = []
    for j in range(len(a[0]) if width is None else width):
        r = len(pivots)
        i = next((i for i in range(r, len(a)) if a[i][j]), None)
        if i is None:
            continue
        a[r], a[i] = a[i], a[r]
        pivot = a[r][j]
        a[r] = [v/pivot for v in a[r]]
        for i, row in enumerate(a):
            if i != r and row[j]:
                multiplier = row[j]
                a[i] = [x - multiplier*y for x,y in zip(row, a[r])]
        pivots.append(j)
    return a, pivots


def geometry(x, terms):
    reduced, pivots = rref(x)
    free = set(range(len(terms))) - set(pivots)
    identifiable = [terms[j] for i,j in enumerate(pivots) if all(not reduced[i][h] for h in free)]
    columns = list(zip(*x))
    groups = {}
    for term, column in zip(terms, columns):
        sign = column[0]
        signature = tuple(sign*v for v in column)
        groups.setdefault(signature, []).append((term, sign))
    aliases = [[("+" if s == group[0][1] else "-")+name for name,s in group]
               for group in groups.values() if len(group) > 1]
    partial = []
    for i,j in itertools.combinations(range(len(terms)), 2):
        cross = sum(a*b for a,b in zip(columns[i], columns[j]))
        if 0 < abs(cross) < len(x):
            partial.append([terms[i], terms[j], str(Fraction(cross, len(x)))])
    return {"runs":len(x), "rank":len(pivots), "terms":len(terms), "estimable":identifiable,
            "signed_aliases":aliases, "partial_inner_products":partial}, pivots


def analyze(rows, terms):
    return geometry(matrix(rows, terms), terms)[0]


def screening(names, rows, terms, target, count=None):
    j = terms.index(target)
    candidates = []
    for name in names:
        x = matrix(augment(rows, name, count), terms)
        info, _ = geometry(x, terms)
        score = sum(abs(sum(row[j]*row[k] for row in x)) for k in range(len(terms)) if k != j)
        candidates.append({"flip":name, "estimable":target in info["estimable"],
                           "cross_sum":score, "rank":info["rank"]})
    return sorted(candidates, key=lambda c: (not c["estimable"], c["cross_sum"], c["flip"]))


def validate_effects(spec, terms):
    beta = spec["effects"]
    if not isinstance(beta, dict) or set(beta) - set(terms):
        raise ValueError("effects must use working-model terms (1, A, AB, ...)")
    if any(type(v) not in (float,int) or not math.isfinite(v) for v in beta.values()):
        raise ValueError("effects must be finite numeric coefficients")
    sigma = spec.get("sigma", 0)
    if type(sigma) not in (float,int) or not math.isfinite(sigma) or sigma < 0:
        raise ValueError("sigma must be finite and nonnegative")
    if type(spec.get("seed",0)) is not int:
        raise ValueError("seed must be an integer")
    if spec.get("target") not in terms:
        raise ValueError("target must be a working-model term")
    return [beta.get(term, 0) for term in terms]


def responses(x, beta, sigma, seed):
    rng = random.Random(seed)
    return [sum(a*b for a,b in zip(row, beta)) + sigma*rng.gauss(0,1) for row in x]


def contrasts(x, y, terms):
    return {t: sum(row[j]*v for row,v in zip(x,y))/len(x) for j,t in enumerate(terms)}


def estimate(x, terms, y, info, pivots):
    # Pick one independent column basis. Only report parameters unique over all fits.
    columns = [tuple(row[j] for row in x) for j in pivots]
    gram = [[sum(a*b for a,b in zip(col,other)) for other in columns] for col in columns]
    rhs = [sum(a*b for a,b in zip(col,y)) for col in columns]
    normal, _ = rref([row+[value] for row,value in zip(gram,rhs)], len(pivots))
    return {terms[j]:float(normal[i][-1]) for i,j in enumerate(pivots) if terms[j] in info["estimable"]}


def experiment(spec):
    names, base, terms = design(spec)
    beta = validate_effects(spec, terms)
    choices = screening(names, base, terms, spec["target"], spec.get("append"))
    flip = spec.get("flip", "targeted")
    if flip == "targeted":
        flip = choices[0]["flip"]
    augmented = augment(base, flip, spec.get("append"))
    x = matrix(augmented, terms)
    y = responses(x, beta, spec.get("sigma",0), spec.get("seed",0))
    report = {"spec":spec, "terms":terms, "chosen_flip":flip, "candidates":choices}
    for label, n in (("before",len(base)), ("after",len(x))):
        info, pivots = geometry(x[:n], terms)
        info["marginal_contrast"] = contrasts(x[:n], y[:n], terms)
        info["estimable_ols"] = estimate(x[:n], terms, y[:n], info, pivots)
        report[label] = info
    report["run_sheet"] = [{"run":i+1, "block":"base" if i<len(base) else "append", **row, "y":v}
                           for i,(row,v) in enumerate(zip(augmented,y))]
    return report
