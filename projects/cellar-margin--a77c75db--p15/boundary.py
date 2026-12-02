"""Three-class Wine score geometry in training-set standard-deviation units."""
from fractions import Fraction
from math import hypot
import json
import os
import tempfile
from pathlib import Path

import numpy as np

FEATURES = ("alcohol", "malic_acid", "ash", "alcalinity_of_ash", "magnesium",
            "total_phenols", "flavanoids", "nonflavanoid_phenols", "proanthocyanins",
            "color_intensity", "hue", "od280/od315_of_diluted_wines", "proline")
MARGIN = 1e-5
TOL = 1e-9


def save_json(path, obj):
    data = json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    path = Path(path)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                     delete=False) as tmp:
        tmp_name = tmp.name
    try:
        Path(tmp_name).write_text(data, encoding="utf-8")
        os.replace(tmp_name, path)
    finally:
        Path(tmp_name).unlink(missing_ok=True)


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def vector(values, shape, label):
    # Preserve individual JSON scalar types until mixed lists have been checked.
    elements = np.asarray(values, dtype=object)
    valid = (int, float, np.integer, np.floating)
    error = f"{label} 必须包含有限数值，形状应为 {shape}"
    if elements.shape != shape or any(isinstance(v, (bool, np.bool_)) or
                                      not isinstance(v, valid) for v in elements.flat):
        raise ValueError(error)
    try:
        array = elements.astype(float)
    except (OverflowError, ValueError) as exc:
        raise ValueError(error) from exc
    if not np.isfinite(array).all():
        raise ValueError(error)
    return array


def integer(value):
    return isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_))


def valid_classes(values):
    if not isinstance(values, (list, tuple, np.ndarray)):
        return False
    array = np.asarray(values, dtype=object)
    return array.shape == (3,) and all(integer(v) and v == k for k, v in enumerate(array, 1))


class Model:
    def __init__(self, state):
        if (not isinstance(state, dict) or state.get("format") != "wine-linear-1"
                or state.get("features") != list(FEATURES) or not valid_classes(state.get("classes"))):
            raise ValueError("模型版本、类别或特征顺序与 Wine 格式不符")
        for key in ["mean", "scale", "low", "high", "weights", "bias"]:
            shape = {"weights": (3, 13), "bias": (3,)}.get(key, (13,))
            setattr(self, key, vector(state.get(key), shape, key))
        if np.any(self.scale <= 0) or np.any(self.low > self.high):
            raise ValueError("模型标准差或范围无效")

    def scores(self, raw):
        z = (vector(raw, (13,), "测量值") - self.mean) / self.scale
        score = self.bias + self.weights @ z
        if not np.isfinite(score).all():
            raise ValueError("测量值超过模型浮点计算范围")
        return score

    def predict(self, raw):
        return int(np.argmax(self.scores(raw))) + 1


def named(raw):
    return dict(zip(FEATURES, raw.tolist()))


def raw_input(obj):
    if not isinstance(obj, dict) or set(obj) != set(FEATURES):
        raise ValueError("样本 JSON 必须包含全部 13 个命名列，键名可通过 features 查看")
    return vector([obj[k] for k in FEATURES], (13,), "测量值")


def dot(left, right):
    return sum(a * b for a, b in zip(left, right))


def nearest(normals, offsets):
    """Exact projection of zero onto one or two rational half-spaces."""
    zero = [Fraction(0)] * len(normals[0])
    if all(b <= 0 for b in offsets):
        return zero
    norms = [dot(row, row) for row in normals]
    candidates = []
    for row, b, square in zip(normals, offsets, norms):
        if square:
            candidates.append([b * v / square for v in row])
    if len(normals) == 2:
        cross = dot(normals[0], normals[1])
        determinant = norms[0] * norms[1] - cross * cross
        if determinant:
            first = (offsets[0] * norms[1] - offsets[1] * cross) / determinant
            second = (offsets[1] * norms[0] - offsets[0] * cross) / determinant
            candidates.append([first*x + second*y for x, y in zip(*normals)])
    feasible = (p for p in candidates if all(dot(a, p) >= b for a, b in zip(normals, offsets)))
    return min(feasible, key=lambda p: dot(p, p), default=None)


def project(normals, offsets):
    """Array interface for the standalone half-space projection."""
    point = nearest([[Fraction(float(v)) for v in row] for row in normals],
                    [Fraction(float(v)) for v in offsets])
    return None if point is None else np.array(point, dtype=float)


def alternative(model, raw, target_class, movable):
    raw = vector(raw, (13,), "测量值")
    current_scores = model.scores(raw)
    source = int(np.argmax(current_scores))
    if not integer(target_class) or target_class not in (1, 2, 3) or target_class == source + 1:
        raise ValueError("目标须为不同于当前预测的 Wine 整数类别")
    try:
        movable = list(movable)
    except TypeError as exc:
        raise ValueError("可动列须为一组整数列号") from exc
    if any(not integer(i) or i not in range(13) for i in movable) or len(set(movable)) != len(movable):
        raise ValueError("可动列重复或无效")
    movable = list(map(int, movable))
    target_class = int(target_class)
    target = target_class - 1
    others = [i for i in range(3) if i != target]
    # Keep both differences and the margin exact even when logits dwarf the margin.
    scales = list(map(Fraction, model.scale))
    exact_raw = list(map(Fraction, raw))
    z_exact = [(x - Fraction(mu)) / sigma for x, mu, sigma in zip(exact_raw, model.mean, scales)]
    weights = [list(map(Fraction, row)) for row in model.weights]
    A, b = [], []
    for j in others:
        normal = [u - v for u, v in zip(weights[target], weights[j])]
        intercept = Fraction(model.bias[target]) - Fraction(model.bias[j])
        A.append([normal[i] for i in movable])
        b.append(Fraction(MARGIN) - intercept - dot(normal, z_exact))

    def restore(step):
        candidate = raw.copy()
        for i, delta in zip(movable, step):
            candidate[i] = float(exact_raw[i] + scales[i] * delta)
        return candidate

    pair_index = others.index(source)
    pair_point = nearest([A[pair_index]], [b[pair_index]])
    pair_distance = None
    pair_prediction = None
    if pair_point is not None:
        pair_distance = hypot(*pair_point)
        pair_prediction = model.predict(restore(pair_point))

    # Score decomposition is oriented source minus target, in original predictions.
    z = (raw - model.mean) / model.scale
    contributions = (model.weights[source] - model.weights[target]) * z
    result = dict(target=target_class, source=source+1, pair_lower_bound=pair_distance,
                  pair_prediction=pair_prediction, original_gap=float(current_scores[source]-current_scores[target]),
                  gap_intercept=float(model.bias[source]-model.bias[target]),
                  gap_contributions=named(contributions))
    step = nearest(A, b)
    if step is None:
        return dict(result, status="unreachable",
                    reason="empty_intersection" if movable else "all_features_frozen")
    candidate = restore(step)
    # Converting the ideal point back to 13 binary64 values can lose the margin.
    represented = [(Fraction(candidate[i]) - exact_raw[i]) / scales[i] for i in movable]
    if any(dot(a, represented) < rhs - Fraction(TOL) for a, rhs in zip(A, b)):
        raise ArithmeticError("候选转回浮点测量值后未保持规定分差，拒绝输出候选")
    verified_scores = model.scores(candidate)
    prediction = model.predict(candidate)
    lead = float(verified_scores[target] - max(verified_scores[others]))
    if prediction != target_class or lead < MARGIN - TOL:
        raise ArithmeticError("重预测未能核实目标类别及分差，拒绝输出候选")
    outside = (candidate < model.low) | (candidate > model.high)
    return dict(result, status="verified", distance=hypot(*step),
                candidate=named(candidate), raw_change=named(candidate - raw),
                prediction=prediction, target_lead=lead, scores=verified_scores.tolist(),
                outside_training_range=[FEATURES[i] for i in np.flatnonzero(outside)])
