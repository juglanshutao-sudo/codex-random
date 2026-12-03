"""Move a joint and compare exact generic/realized ranks of proposed braces."""
import argparse
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
from pathlib import Path
import sys

from rigidity import brace_proof, generic_basis, motion_certificate, rigidity_matrix


MAX_COMPONENT_DIGITS = 320


def coordinate(value):
    if type(value) not in (int, str):
        raise ValueError("坐标须为整数、小数或有理数字符串")
    raw = str(value).strip()
    if len(raw) > 2 * MAX_COMPONENT_DIGITS + 2:
        raise ValueError("坐标文本最多 642 个字符")
    if "e" in raw.lower():
        try:
            if abs(int(raw.lower().split("e", 1)[1])) > 160:
                raise ValueError("十进制指数的绝对值最多为 160")
            if not Decimal(raw).is_finite():
                raise ValueError("坐标必须是有限数")
        except InvalidOperation as exc:
            raise ValueError("无效的十进制坐标") from exc
    try:
        result = Fraction(raw)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"无效的有理数 {raw!r}") from exc
    if max(len(str(abs(result.numerator))), len(str(result.denominator))) > MAX_COMPONENT_DIGITS:
        raise ValueError("最简分数的分子和分母各至多 320 位")
    return result


def unique_keys(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"JSON 内出现重复键 {name!r}")
        result[name] = value
    return result


def pair(raw, names):
    if (not isinstance(raw, (list, tuple)) or len(raw) != 2 or
            not all(isinstance(v, str) and v in names for v in raw)):
        raise ValueError(f"杆件须引用两个已知顶点，收到 {raw!r}")
    a, b = sorted(names.index(v) for v in raw)
    if a == b:
        raise ValueError(f"不支持自环 {raw!r}")
    return a, b


def parse_model(data):
    if not isinstance(data, dict) or not isinstance(data.get("vertices"), dict):
        raise ValueError("需要含有 vertices 对象的模型")
    vertices = data["vertices"]
    names = list(vertices)
    if not 1 <= len(names) <= 9 or any(not name.strip() for name in names):
        raise ValueError("需要 1 至 9 个非空名称的顶点")
    points = []
    for name, xy in vertices.items():
        if not isinstance(xy, list) or len(xy) != 2:
            raise ValueError(f"{name!r} 缺少二维坐标")
        points.append(tuple(map(coordinate, xy)))
    bars = []
    candidates = []
    seen = set()
    for key, target in (("bars", bars), ("candidates", candidates)):
        raw = data.get(key, [] if key == "candidates" else None)
        if not isinstance(raw, list):
            raise ValueError(f"{key} 须为边数组")
        for item in raw:
            edge = pair(item, names)
            if edge in seen:
                raise ValueError(f"已有相同杆件或候选 {item!r}")
            seen.add(edge)
            target.append(edge)
    return names, points, bars, candidates


def named(edge, names):
    return [names[v] for v in edge]


def proof_text(value):
    top = str(Decimal(value.numerator))
    return top if value.denominator == 1 else top + "/" + str(Decimal(value.denominator))


def describe(names, points, bars, candidates):
    n = len(names)
    basis, rejections = generic_basis(n, bars)
    actual, trivial, flex, vector = motion_certificate(points, bars)
    threshold = max(0, 2 * n - 3)
    rows = rigidity_matrix(points, bars)
    witness = None
    if vector is not None:
        residuals = [sum(v * w for v, w in zip(row, vector)) for row in rows]
        witness = {"velocities": {name: list(map(proof_text, vector[2*i:2*i+2])) for i, name in enumerate(names)},
                   "bar_residuals": list(map(proof_text, residuals)), "trivial_plus_witness_rank": trivial + 1}
    options = []
    for edge in candidates:
        enhanced, _ = generic_basis(n, basis + [edge])
        candidate_row = rigidity_matrix(points, [edge])[0]
        kind, certificate = brace_proof(rows, candidate_row)
        if kind == "unit_rate_motion":
            proof = {"kind": kind, "velocities": {name: list(map(proof_text, certificate[2*i:2*i+2]))
                                                 for i, name in enumerate(names)}}
        else:
            proof = {"kind": kind, "terms": [{"edge": named(bar, names), "weight": proof_text(weight)}
                                             for bar, weight in zip(bars, certificate) if weight]}
        options.append({"edge": named(edge, names), "generic_gain": len(enhanced) - len(basis),
                        "realized_gain": int(kind == "unit_rate_motion"), "realized_proof": proof})
    return {
        "model": {"vertices": {name: list(map(str, xy)) for name, xy in zip(names, points)},
                  "bars": [named(e, names) for e in bars], "candidates": [named(e, names) for e in candidates]},
        "count_threshold": threshold, "count_predicts_rigid": len(bars) >= threshold,
        "generic_rank": len(basis), "generic_rigid": len(basis) == threshold,
        "realized_rank": actual, "first_order_rigid": flex == 0, "rank_gap": len(basis) - actual,
        "generic_basis": [named(e, names) for e in basis],
        "overfull_subsets": [{"rejected_edge": named(e, names), "vertices": named(vs, names),
                              "capacity": 2 * len(vs) - 3, "bars": [named(b, names) for b in es]}
                             for e, vs, es in rejections],
        "trivial_dimension": trivial, "internal_motion_dimension": flex,
        "witness": witness, "brace_options": options,
    }


def analyze(data, moves=(), brace=None):
    names, points, bars, candidates = parse_model(data)
    states = {"original": describe(names, points, bars, candidates)}
    for name, x, y in moves:
        if name not in names:
            raise ValueError(f"未知顶点 {name!r}")
        points[names.index(name)] = (coordinate(x), coordinate(y))
    if moves:
        states["moved"] = describe(names, points, bars, candidates)
    if brace:
        edge = pair(brace, names)
        if edge not in candidates:
            raise ValueError("所选撑杆须位于当前模型的 candidates 数组内")
        bars.append(edge)
        candidates.remove(edge)
        states["braced"] = describe(names, points, bars, candidates)
    return states


def print_study(states):
    labels = {"original": "原始", "moved": "移动后", "braced": "加撑后"}
    for stage, result in states.items():
        model = result["model"]
        print(f"\n{labels[stage]}  |  {len(model['vertices'])} 点，{len(model['bars'])} 杆")
        print(f"  计数阈值 {result['count_threshold']}，满足 {'是' if result['count_predicts_rigid'] else '否'}")
        print(f"  一般秩 {result['generic_rank']}，坐标秩 {result['realized_rank']}，内部速度维数 {result['internal_motion_dimension']}")
        for issue in result["overfull_subsets"]:
            print(f"  过密子集 {', '.join(issue['vertices'])}，{len(issue['bars'])} 杆 > {issue['capacity']}")
        if result["witness"]:
            velocities = result["witness"]["velocities"]
            print("  一阶速度 " + "  ".join(f"{v}=({x},{y})" for v, (x, y) in velocities.items()))
        for candidate in result["brace_options"]:
            print(f"  撑杆 {'—'.join(candidate['edge'])}  一般秩 +{candidate['generic_gain']}  坐标秩 +{candidate['realized_gain']}")
    print("\n速度和秩描述当前构形的一阶长度约束。有限机构运动需要另行判断。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="UTF-8 JSON 模型")
    parser.add_argument("--move", action="append", nargs=3, metavar=("VERTEX", "X", "Y"), help="替换坐标，可重复")
    parser.add_argument("--brace", nargs=2, metavar=("A", "B"), help="安装一个已列候选撑杆")
    parser.add_argument("--json", action="store_true", help="返回每阶段完整证书")
    parser.add_argument("--save", type=Path, help="保存末阶段模型，可作为下次输入")
    args = parser.parse_args()
    try:
        data = json.loads(args.model.read_text(encoding="utf-8"), parse_float=str, object_pairs_hook=unique_keys)
        states = analyze(data, args.move or (), args.brace)
        if args.save:
            latest = list(states.values())[-1]["model"]
            args.save.write_text(json.dumps(latest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps(states, ensure_ascii=False, indent=2))
        else:
            print_study(states)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"模型错误：{exc}\n")


if __name__ == "__main__":
    main()
