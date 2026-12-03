"""Weighted orientation fitting from paired directions. All matrices act on column vectors."""
import argparse
import json
import math
import sys

import numpy as np


TIE_TOL = 64 * np.finfo(float).eps
WEAK_GAP = 1e-6


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复 JSON 字段 {key!r}")
        result[key] = value
    return result


def number(x, field):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"{field} 需要有限数字")
    try:
        out = float(x)
    except OverflowError as exc:
        raise ValueError(f"{field} 超出浮点范围") from exc
    if not math.isfinite(out):
        raise ValueError(f"{field} 需要有限数字")
    return out


def direction(value, field):
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError(f"{field} 需要三维坐标")
    xyz = np.array([number(x, field) for x in value])
    scale = np.max(np.abs(xyz))
    if not scale:
        raise ValueError(f"{field} 是零向量")
    xyz = xyz / scale
    return xyz / np.linalg.norm(xyz)


def observations(document):
    rows = document.get("observations") if isinstance(document, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError("observations 需要至少一条成对观测")
    names, refs, measured, weights = [], [], [], []
    seen = set()
    for i, item in enumerate(rows):
        if not isinstance(item, dict):
            raise ValueError(f"第 {i+1} 条观测需要对象")
        name = item.get("id")
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError(f"第 {i+1} 条观测需要唯一的非空 id")
        seen.add(name)
        names.append(name)
        refs.append(direction(item.get("reference"), f"{name}.reference"))
        measured.append(direction(item.get("measured"), f"{name}.measured"))
        weight = number(item.get("weight", 1), f"{name}.weight")
        if weight <= 0:
            raise ValueError(f"{name}.weight 需要大于零")
        weights.append(weight)
    return names, np.asarray(refs), np.asarray(measured), np.asarray(weights)


def rotation(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def basis_member(projector):
    # A fixed coordinate axis makes the choice invariant to LAPACK's arbitrary eigenbasis.
    diagonal = np.diag(projector)
    index = np.flatnonzero(diagonal >= np.max(diagonal) - TIE_TOL)[0]
    q = projector[:, index].copy()
    q /= np.linalg.norm(q)
    return q if q[index] >= 0 else -q


def spectrum(b):
    # Accept either one moment or a batch of independent 3×3 moments.
    trace = np.trace(b, axis1=-2, axis2=-1)
    z = np.stack([b[...,2,1]-b[...,1,2], b[...,0,2]-b[...,2,0],
                  b[...,1,0]-b[...,0,1]], axis=-1)
    k = np.empty((*b.shape[:-2], 4, 4))
    k[...,:3,:3] = b + b.swapaxes(-1,-2) - trace[...,None,None] * np.eye(3)
    k[...,:3,3] = k[...,3,:3] = z
    k[...,3,3] = trace
    return np.linalg.eigh(k)


def classify(eigen):
    if eigen[-2] >= eigen[-1] - TIE_TOL:
        return "numerically_tied"
    if eigen[-1] - eigen[-2] < WEAK_GAP:
        return "weakly_constrained"
    return "resolved"


def separation(q, p):
    # For unit quaternions, the shorter chord is 2 sin(rotation_angle / 4).
    chord = min(np.linalg.norm(q-p), np.linalg.norm(q+p))
    return math.degrees(4 * math.asin(min(1., chord / 2)))


def normalized_weights(weights):
    scaled = weights / weights.max()
    fractions = scaled / np.sum(scaled)
    if not np.all(fractions > 0):
        raise ValueError("权重动态范围超过可表达的相对精度")
    return fractions


def cross_moment(refs, measured, fractions):
    # Pairwise reduction on the contiguous, observation axis limits accumulation error.
    return np.array([[np.sum(fractions * m * r) for r in refs.T] for m in measured.T])


def fit(refs, measured, weights):
    fractions = normalized_weights(weights)
    eigen, vectors = spectrum(cross_moment(refs, measured, fractions))
    gap = float(eigen[-1] - eigen[-2])
    active = vectors[:, eigen >= eigen[-1] - TIE_TOL]
    projector = active @ active.T
    q = basis_member(projector)
    matrix = rotation(q)
    predicted = refs @ matrix.T
    errors = 0.5 * np.sum((measured-predicted)**2, axis=1)
    sines = np.linalg.norm(np.cross(predicted, measured), axis=1)
    cosines = np.sum(predicted * measured, axis=1)
    angles = np.degrees(np.arctan2(sines, cosines))
    status = classify(eigen)
    alt = None
    if active.shape[1] > 1:
        other = basis_member(projector - np.outer(q,q))
        alt_matrix = rotation(other)
        alt_losses = 0.5 * np.sum((refs @ alt_matrix.T - measured)**2, axis=1)
        alt = {"quaternion_xyzw":other.tolist(), "rotation_matrix":alt_matrix.tolist(),
               "mean_loss": float(fractions @ alt_losses), "separation_deg":separation(q, other)}
    result = {"status":status, "rotation_matrix":matrix.tolist(), "quaternion_xyzw":q.tolist(),
              "mean_loss":float(fractions @ errors), "spectral_minimum":float(1 - eigen[-1]),
              "eigenvalues":eigen.tolist(), "normalized_gap":gap,
              "resolved_top_dimension":active.shape[1], "alternate":alt}
    return result, fractions, angles, predicted, errors


def omission_results(names, refs, measured, weights, fractions, full):
    if len(names) == 1:
        return []
    total = cross_moment(refs, measured, fractions)
    dominant = int(np.argmax(fractions))
    # Removing a dominant row can erase *all* other rows in floating-point subtraction.
    # Recompute its complement once, scaling to the largest remaining original weight.
    special = None
    if fractions[dominant] > 0.5:
        keep = np.arange(len(names)) != dominant
        special = cross_moment(refs[keep], measured[keep], normalized_weights(weights[keep]))
    q_full = np.asarray(full["quaternion_xyzw"])
    changes = []
    for start in range(0, len(names), 256):
        block = slice(start, start + 256)
        f = fractions[block, None, None]
        moments = total - f * measured[block,:,None] * refs[block,None,:]
        remainder = 1 - f
        if special is not None and start <= dominant < start + len(moments):
            i = dominant - start
            moments[i] = special
            remainder[i] = 1
        eigenvalues, vectors = spectrum(moments / remainder)
        for j, eigen in enumerate(eigenvalues):
            i = start + j
            status = classify(eigen)
            angle = shift = None
            if status != "numerically_tied":
                q = vectors[j,:,-1]
                predicted = rotation(q) @ refs[i]
                angle = math.degrees(math.atan2(np.linalg.norm(np.cross(predicted, measured[i])),
                                                predicted @ measured[i]))
                if full["status"] != "numerically_tied":
                    shift = separation(q_full, q)
            changes.append({"removed":names[i], "status":status, "gap":float(eigen[-1] - eigen[-2]),
                            "rotation_shift_deg":shift, "held_out_angle_deg":angle})
    return changes


def solve(document, leave_out=False):
    names, refs, measured, weights = observations(document)
    result, fractions, angles, predictions, errors = fit(refs, measured, weights)
    result["convention"] = "measured = R @ reference (unit directions, xyzw, active)"
    result["observations"] = [
        {"id":n, "weight_fraction":float(w), "angle_deg":float(a), "predicted":p.tolist(),
         "weighted_loss":float(w*e)}
        for n,w,a,p,e in zip(names, fractions, angles, predictions, errors)]
    if leave_out:
        changes = omission_results(names, refs, measured, weights, fractions, result)
        result["leave_one_out"] = changes
        result["leave_one_out_status"] = "complete" if changes else "no_remaining_observations"
    return result


def summary(report):
    print("校准转台  ·  reference → measured")
    labels = {"resolved":"方向可分辨", "weakly_constrained":"约束微弱", "numerically_tied":"数值精度下有多解"}
    print(f"{labels[report['status']]}   谱间隙 {report['normalized_gap']:.8g}   加权平均损失 {report['mean_loss']:.8g}")
    print("右手旋转矩阵（左乘参考方向列向量）")
    for row in report["rotation_matrix"]:
        print(" ".join(f"{v: 11.7f}" for v in row))
    print("观测残差")
    for obs in report["observations"]:
        print(f"  {obs['id']:20s} {obs['angle_deg']:9.5f}°   权重份额 {obs['weight_fraction']:.4f}")
    alt = report["alternate"]
    if alt:
        print(f"备选旋转相距 {alt['separation_deg']:.5f}°；它的加权平均损失为 {alt['mean_loss']:.8g}")
    if "leave_one_out" in report:
        print("逐条剔除后的方向变化与留出预测误差")
        if report["leave_one_out_status"] == "no_remaining_observations":
            print("  只有一条观测，剔除后没有剩余观测可供拟合。")
        for item in report["leave_one_out"]:
            shift = item["rotation_shift_deg"]
            value = "多解，无法唯一比较" if shift is None else f"{shift:.5f}°"
            angle = item["held_out_angle_deg"]
            predicted = "多解" if angle is None else f"{angle:.5f}°"
            print(f"  {item['removed']:20s} 姿态位移 {value}   留出误差 {predicted}")


def main():
    parser = argparse.ArgumentParser(description="由成对的三维方向拟合转台右手旋转")
    parser.add_argument("input", help="观测 JSON，或 - 从标准输入读取")
    parser.add_argument("--json", action="store_true", help="导出机器可读的矩阵、残差和谱信息")
    parser.add_argument("--leave-one-out", action="store_true", help="剔除每条观测后重新拟合")
    args = parser.parse_args()
    try:
        if args.input == "-":
            doc = json.load(sys.stdin, object_pairs_hook=unique_fields)
        else:
            with open(args.input, encoding="utf-8") as source:
                doc = json.load(source, object_pairs_hook=unique_fields)
        report = solve(doc, args.leave_one_out)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            summary(report)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"输入错误：{exc}\n")


if __name__ == "__main__":
    main()
