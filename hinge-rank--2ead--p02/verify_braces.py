"""Verify brace-specific proofs from a saved hinge.py --json report."""
import argparse
from decimal import Decimal
import re
from fractions import Fraction
import json
from pathlib import Path


def proof_value(text):
    if not isinstance(text, str) or not re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", text):
        raise ValueError("证书系数须为整数字符串或规范分数")
    top, _, bottom = text.partition("/")
    return Fraction(int(Decimal(top)), int(Decimal(bottom or "1")))


def row(points, edge):
    a, b = edge
    dx, dy = (points[a][k] - points[b][k] for k in (0, 1))
    result = {}
    for name in points:
        direction = int(name == a) - int(name == b)
        result[name] = dx * direction, dy * direction
    return result


def rates(coefficients, velocities):
    return sum(dx * velocities[n][0] + dy * velocities[n][1]
               for n, (dx, dy) in coefficients.items())


def check_state(state):
    model = state["model"]
    points = {name: tuple(map(Fraction, xy)) for name, xy in model["vertices"].items()}
    bars = {frozenset(e): row(points, e) for e in model["bars"]}
    options = state["brace_options"]
    if [o["edge"] for o in options] != model["candidates"]:
        raise ValueError("候选列表没有逐项对应模型")
    for option in options:
        candidate = row(points, option["edge"])
        proof = option["realized_proof"]
        if option["realized_gain"] == 1 and proof["kind"] == "unit_rate_motion":
            velocity = {name: tuple(map(proof_value, xy)) for name, xy in proof["velocities"].items()}
            if (velocity.keys() != points.keys() or any(len(xy) != 2 for xy in velocity.values()) or
                    any(rates(bar, velocity) for bar in bars.values()) or rates(candidate, velocity) != 1):
                raise ValueError(f"单位导数运动验证失败 {option['edge']}")
        elif option["realized_gain"] == 0 and proof["kind"] == "row_combination":
            total = {name: [Fraction(0), Fraction(0)] for name in points}
            for term in proof["terms"]:
                basis = bars[frozenset(term["edge"])]
                weight = proof_value(term["weight"])
                for n, xy in basis.items():
                    for axis in (0, 1):
                        total[n][axis] += weight * xy[axis]
            if any(tuple(total[n]) != candidate[n] for n in points):
                raise ValueError(f"行线性组合验证失败 {option['edge']}")
        else:
            raise ValueError("证书类型与秩增量不符")
    return len(options)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        states = json.loads(args.report.read_text(encoding="utf-8"))
        if not isinstance(states, dict) or "original" not in states:
            raise ValueError("需要含 original 状态的完整报告")
        checks = sum(check_state(state) for state in states.values())
        print(f"逐项通过 {checks} 份撑杆坐标秩证书。")
    except (ValueError, OSError, KeyError, TypeError, IndexError, ZeroDivisionError) as exc:
        parser.exit(2, f"证书无效：{exc}\n")
