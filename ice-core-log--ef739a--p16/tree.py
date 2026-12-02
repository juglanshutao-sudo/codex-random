"""Numeric CART, reduced-error pruning and auditable inference using plain JSON."""
from collections import Counter
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Sample:
    well: str
    depth: str
    label: str
    values: tuple


def majority(counts):
    return min(counts, key=lambda label: (-counts[label], label))


def fill_values(values, medians):
    return tuple(m if v is None else v for v, m in zip(values, medians))


def grow(rows, features, depth, min_leaf):
    counts = Counter(y for _, y in rows)
    node = {"counts": dict(sorted(counts.items())), "prediction": majority(counts)}
    size = len(rows)
    if not depth or len(counts) == 1 or size < 2 * min_leaf:
        return node

    # Maximize sum_k(count_k^2 / size) over both child nodes, i.e. Gini reduction.
    initial = sum(n * n for n in counts.values())
    best_score = initial / size
    best = None
    for feature in features:
        ordered = sorted((values[feature], y) for values, y in rows)
        right = counts.copy()
        left = Counter()
        left_sq, right_sq = 0, initial
        for i in range(1, size):
            value, y = ordered[i - 1]
            left_sq += 2 * left[y] + 1
            right_sq += 1 - 2 * right[y]
            left[y] += 1
            right[y] -= 1
            following = ordered[i][0]
            if i < min_leaf or size - i < min_leaf or value == following:
                continue
            score = left_sq / i + right_sq / (size - i)
            if score > best_score + 1e-12:
                best_score = score
                midpoint = value / 2 + following / 2
                best = feature, midpoint if value <= midpoint < following else value
    if best is None:
        return node
    feature, threshold = best
    left_rows = [r for r in rows if r[0][feature] <= threshold]
    right_rows = [r for r in rows if r[0][feature] > threshold]
    node.update(feature=feature, threshold=threshold,
                left=grow(left_rows, features, depth - 1, min_leaf),
                right=grow(right_rows, features, depth - 1, min_leaf))
    return node


def fit(train, names, depth, min_leaf):
    medians = []
    for index in range(len(names)):
        present = sorted(r.values[index] for r in train if r.values[index] is not None)
        if not present:
            medians.append(None)
            continue
        mid = len(present) // 2
        lo, hi = present[(len(present) - 1) // 2], present[mid]
        medians.append(lo if lo == hi else lo / 2 + hi / 2)
    active = [i for i, m in enumerate(medians) if m is not None]
    if not active:
        raise ValueError("training wells have no measured features")
    rows = [(fill_values(r.values, medians), r.label) for r in train]
    return {"format":"facies-tree/1", "features":names, "medians":medians,
            "tree":grow(rows, active, depth, min_leaf)}


def usable(row, medians):
    return any(x is not None and m is not None for x, m in zip(row.values, medians))


def prune(model, validation):
    medians = model["medians"]
    examples = [(fill_values(r.values, medians), r.label) for r in validation if usable(r, medians)]
    audit = []
    def visit(node, rows, path):
        leaf_errors = sum(y != node["prediction"] for _, y in rows)
        if "feature" not in node:
            return leaf_errors
        index, limit = node["feature"], node["threshold"]
        left = [r for r in rows if r[0][index] <= limit]
        right = [r for r in rows if r[0][index] > limit]
        errors = visit(node["left"], left, path + "L") + visit(node["right"], right, path + "R")
        collapse = leaf_errors <= errors
        audit.append({"node":path, "validation_rows":len(rows), "leaf_errors":leaf_errors,
                      "subtree_errors":errors, "collapsed":collapse})
        if collapse:
            for key in ("left", "right", "feature", "threshold"):
                del node[key]
            return leaf_errors
        return errors
    visit(model["tree"], examples, "root")
    return audit


def predict(model, row):
    names, medians = model["features"], model["medians"]
    record = {"well":row.well, "depth":row.depth, "predicted":None, "leaf":None,
              "leaf_counts":{}, "missing":[n for n,v in zip(names, row.values) if v is None],
              "path":[]}
    if not usable(row, medians):
        record["status"] = "insufficient-logs"
        return record
    node = model["tree"]
    location = "root"
    while "feature" in node:
        idx, limit = node["feature"], node["threshold"]
        observed = row.values[idx]
        value = medians[idx] if observed is None else observed
        side = "left" if value <= limit else "right"
        record["path"].append({"node":location, "feature":names[idx], "observed":observed,
                               "used":value, "threshold":limit, "operator":"<=" if side=="left" else ">"})
        location += "L" if side == "left" else "R"
        node = node[side]
    record.update(status="predicted", predicted=node["prediction"], leaf=location,
                  leaf_counts=node["counts"])
    return record


def leaves(node):
    return leaves(node["left"]) + leaves(node["right"]) if "left" in node else 1


ABSTAIN = "[insufficient logs]"


def metrics(actual, guesses):
    guesses = [ABSTAIN if x is None else x for x in guesses]
    labels = sorted(set(actual) | set(guesses))
    matrix = Counter(zip(actual, guesses))
    truth, estimates = Counter(actual), Counter(guesses)
    correct = sum(matrix[x, x] for x in truth)
    scores = {x: 2 * matrix[x, x] / (truth[x] + estimates[x]) for x in sorted(truth)}
    return {"samples":len(actual), "correct":correct, "accuracy":correct / len(actual),
            "macro_f1":sum(scores.values()) / len(scores), "f1":scores,
            "axes":"rows=true, columns=predicted", "labels":labels,
            "matrix":[[matrix[a, b] for b in labels] for a in labels]}


def validate_model(model):
    def fail():
        raise ValueError("invalid or incompatible facies-tree model")
    def number(x):
        return type(x) in (int, float) and math.isfinite(x)
    if not isinstance(model, dict) or model.get("format") != "facies-tree/1":
        fail()
    names, medians = model.get("features"), model.get("medians")
    if (not isinstance(names, list) or not names or not all(isinstance(n, str) and n for n in names)
            or len(set(names)) != len(names) or not isinstance(medians, list) or len(medians) != len(names)
            or not any(x is not None for x in medians) or not all(x is None or number(x) for x in medians)):
        fail()
    def visit(n, depth):
        if not isinstance(n, dict) or depth > 30:
            fail()
        counts = n.get("counts")
        if (not isinstance(counts, dict) or not counts or
                not all(isinstance(k, str) and k and type(v) is int and v > 0 for k, v in counts.items())
                or n.get("prediction") != majority(counts)):
            fail()
        if set(n) == {"counts", "prediction"}:
            return Counter(counts)
        if set(n) != {"counts", "prediction", "feature", "threshold", "left", "right"}:
            fail()
        idx = n["feature"]
        if (type(idx) is not int or not 0 <= idx < len(names) or medians[idx] is None
                or not number(n["threshold"])):
            fail()
        if visit(n["left"], depth+1) + visit(n["right"], depth+1) != Counter(counts):
            fail()
        return Counter(counts)
    visit(model.get("tree"), 0)
    return model
