"""Check a received sparse-polynomial witness using plain field evaluation.

The checker shares input-domain validation with the planner. It never fits a model.
"""
from algebra import parse_sheet


class Disagreement(ValueError):
    """A specific certificate field fails an independently computed equality."""


def same(path, supplied, expected):
    # Python's bool/int equality would silently accept true for coefficient 1.
    if type(supplied) is not type(expected):
        raise Disagreement(f"{path}: expected {type(expected).__name__}, got {type(supplied).__name__}")
    if isinstance(expected, list):
        if len(supplied) != len(expected):
            raise Disagreement(f"{path}: expected {len(expected)} entries, got {len(supplied)}")
        for i, (actual, target) in enumerate(zip(supplied, expected)):
            same(f"{path}[{i}]", actual, target)
    elif isinstance(expected, dict):
        if set(supplied) != set(expected):
            raise Disagreement(f"{path}: expected fields {sorted(expected)}, got {sorted(supplied)}")
        for name, value in expected.items():
            same(f"{path}.{name}", supplied[name], value)
    elif supplied != expected:
        raise Disagreement(f"{path}: expected {expected!r}, got {supplied!r}")


def checked_terms(candidate, m):
    p, g, (lo, hi) = m["p"], m["g"], m["exponents"]
    terms = candidate.get("terms")
    if type(terms) is not list or len(terms) > m["max_terms"]:
        raise Disagreement("terms: expected a list within the declared term budget")
    highest = lo-1
    characteristic = [1]
    for index, term in enumerate(terms):
        path = f"terms[{index}]"
        if type(term) is not dict:
            raise Disagreement(f"{path}: expected an object")
        e, c = term.get("exponent"), term.get("coefficient")
        if type(e) is not int or not highest < e <= hi:
            raise Disagreement(f"{path}.exponent: must be in range, distinct and sorted")
        if type(c) is not int or not 1 <= c < p:
            raise Disagreement(f"{path}.coefficient: expected a nonzero field element")
        r = pow(g, e, p)
        same(path, term, dict(exponent=e, coefficient=c, root=r))
        # Multiply the descending coefficient vector by z-r.
        extended = characteristic + [0]
        for i, a in enumerate(characteristic):
            extended[i+1] = (extended[i+1] - r*a) % p
        characteristic = extended
        highest = e
    return terms, characteristic


def replay(rows, terms, p):
    result = []
    for x, y in rows:
        predicted = sum(term["coefficient"] * pow(x, term["exponent"], p) for term in terms) % p
        result.append(dict(x=x, observed=y, predicted=predicted, residual=(y-predicted)%p))
    return result


def check(sheet, candidate):
    m, train, held = parse_sheet(sheet)
    try:
        if type(candidate) is not dict:
            raise Disagreement("report: expected an object")
        claimed = candidate.get("status")
        if claimed not in ("checked", "training_only", "holdout_mismatch"):
            return dict(status="unsupported_certificate",
                        reason="a completed training candidate is required for direct evaluation")
        base_fields = {"model", "training_count", "holdout_count", "status", "terms", "linear_complexity",
                       "characteristic_desc", "train_check", "holdout_check"}
        coverage_fields = {"distinct_training_points", "fresh_field_points"}
        if set(candidate) not in (base_fields, base_fields | coverage_fields):
            raise Disagreement("report: expected all candidate fields; coordinate counts come as a pair")
        lo, hi = m["exponents"]
        if len(train) < 2*m["max_terms"] or (m["max_terms"] and hi-lo >= m["order"]):
            raise Disagreement("model: this design does not meet the bounded-uniqueness conditions")
        for field, target in (("model",m), ("training_count",len(train)), ("holdout_count",len(held))):
            same(field, candidate.get(field), target)
        unique_train = len({x for x,y in train})
        for field, target in (("distinct_training_points",unique_train),
                              ("fresh_field_points",m["p"]-unique_train-len(held))):
            # Existing V1 reports predate both coordinate-count fields.
            if field in candidate:
                same(field, candidate[field], target)
        terms, characteristic = checked_terms(candidate, m)
        same("linear_complexity", candidate.get("linear_complexity"), len(terms))
        same("characteristic_desc", candidate.get("characteristic_desc"), characteristic)
        measured = replay(train, terms, m["p"])
        for index, row in enumerate(measured):
            if row["residual"]:
                raise Disagreement(f"train[{index}] at x={row['x']}: candidate predicts {row['predicted']}, observed {row['observed']}")
        same("train_check", candidate.get("train_check"), measured)
        checked = replay(held, terms, m["p"])
        same("holdout_check", candidate.get("holdout_check"), checked)
        failed = [i for i,row in enumerate(checked) if row["residual"]]
        observed_status = "holdout_mismatch" if failed else "checked" if held else "training_only"
        same("status", claimed, observed_status)
        return dict(status="valid_certificate", candidate_status=observed_status,
                    verified_terms=len(terms), verified_training=len(train), verified_holdout=len(held),
                    failed_holdout_rows=failed)
    except Disagreement as exc:
        return dict(status="invalid_certificate", reason=str(exc))
