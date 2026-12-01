"""Three-class Wine score geometry in training-set standard-deviation units."""
import itertools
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
    arr = np.asarray(values)
    if arr.shape != shape or arr.dtype.kind not in "iuf" or not np.isfinite(arr).all():
        raise ValueError(f"{label} 必须包含有限数值，形状应为 {shape}")
    return arr.astype(float)


class Model:
    def __init__(self, state):
        if (not isinstance(state, dict) or state.get("format") != "wine-linear-1"
                or state.get("features") != list(FEATURES) or state.get("classes") != [1, 2, 3]):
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


def project(normals, offsets):
    """Project 0 onto the intersection A d >= b of at most two half-spaces."""
    zero = np.zeros(normals.shape[1])
    if np.all(offsets <= 0):
        return zero
    if zero.size == 0:
        return None
    candidates = []
    for size in range(1, len(offsets) + 1):
        for subset in itertools.combinations(range(len(offsets)), size):
            ids = list(subset)
            point, _, rank, _ = np.linalg.lstsq(normals[ids], offsets[ids], rcond=None)
            if rank == size and np.all(normals @ point >= offsets - TOL):
                candidates.append(point)
    return min(candidates, key=np.linalg.norm, default=None)


def alternative(model, raw, target_class, movable):
    raw = vector(raw, (13,), "测量值")
    current_scores = model.scores(raw)
    source = int(np.argmax(current_scores))
    if target_class not in (1, 2, 3) or target_class == source + 1:
        raise ValueError("目标须为不同于当前预测的 Wine 类别")
    if len(movable) != len(set(movable)) or any(i not in range(13) for i in movable):
        raise ValueError("可动列重复或无效")
    movable = list(movable)
    target = target_class - 1
    others = [i for i in range(3) if i != target]
    A = (model.weights[target] - model.weights[others])[:, movable]
    b = current_scores[others] - current_scores[target] + MARGIN
    pair_normal = A[others.index(source)]
    pair_point = project(pair_normal[None, :], b[[others.index(source)]])
    pair_distance = None
    pair_prediction = None
    if pair_point is not None:
        pair_distance = float(np.linalg.norm(pair_point))
        pair_raw = raw.copy()
        pair_raw[movable] += model.scale[movable] * pair_point
        pair_prediction = model.predict(pair_raw)

    # Score decomposition is oriented source minus target, in original predictions.
    z = (raw - model.mean) / model.scale
    contributions = (model.weights[source] - model.weights[target]) * z
    result = dict(target=target_class, source=source+1, pair_lower_bound=pair_distance,
                  pair_prediction=pair_prediction, original_gap=float(current_scores[source]-current_scores[target]),
                  gap_intercept=float(model.bias[source]-model.bias[target]),
                  gap_contributions=named(contributions))
    step = project(A, b)
    if step is None:
        return dict(result, status="unreachable",
                    reason="empty_intersection" if movable else "all_features_frozen")
    candidate = raw.copy()
    candidate[movable] += step * model.scale[movable]
    verified_scores = model.scores(candidate)
    prediction = model.predict(candidate)
    lead = float(verified_scores[target] - max(verified_scores[others]))
    if prediction != target_class or lead < MARGIN - TOL:
        raise ArithmeticError("重预测未能核实目标类别及分差，拒绝输出候选")
    outside = (candidate < model.low) | (candidate > model.high)
    return dict(result, status="verified", distance=float(np.linalg.norm(step)),
                candidate=named(candidate), raw_change=named(candidate - raw),
                prediction=prediction, target_lead=lead, scores=verified_scores.tolist(),
                outside_training_range=[FEATURES[i] for i in np.flatnonzero(outside)])
