"""按实际时刻验证两件量块的漂移消除阶数。仅用标准库。"""
import argparse
from decimal import Decimal
from fractions import Fraction as F
import json
from pathlib import Path
import sys


def rational(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("时刻、长度和系数应为有限整数、小数或分数字符串")
    try:
        return F(value)
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError(f"无效有理数 {value!r}") from exc


def order_for(m, scheme):
    size = 2**m
    if scheme == "ptm":
        return "".join("AB"[i.bit_count() % 2] for i in range(size))
    if scheme == "ab":
        return "AB" * (size // 2)
    if scheme == "abba":
        return "ABBA" * (size // 4)
    if not isinstance(scheme, str) or len(scheme) != size or set(scheme) != {"A", "B"}:
        raise ValueError("scheme 应为 ptm、ab、abba 或指定长度的 A/B 字符串")
    if scheme.count("A") != scheme.count("B"):
        raise ValueError("A 与 B 的测量次数必须相等")
    return scheme


def schedule(config, order):
    """显式时刻是已观测时刻。模拟延迟仅用于生成模式。"""
    if "times" in config:
        if "a_delay" in config:
            raise ValueError("times 已是实际时刻，请去掉 a_delay")
        values = config["times"]
        if not isinstance(values, list) or len(values) != len(order):
            raise ValueError("times 须按排程逐条提供，每次测量一个时刻")
        times = [rational(x) for x in values]
        if any(right <= left for left, right in zip(times, times[1:])):
            raise ValueError("实际时刻必须严格递增")
        return times
    delay = rational(config.get("a_delay", 0))
    if not 0 <= delay < 1:
        raise ValueError("模拟 A 延迟须满足 0 ≤ δ < 1 个采样间隔")
    return [F(i) + (delay if block == "A" else 0) for i, block in enumerate(order)]


def polynomial(coefficients, time):
    value = F(0)
    for c in reversed(coefficients):
        value = value * time + c
    return value


def analyze(config):
    if not isinstance(config, dict):
        raise ValueError("输入须是 JSON 对象")
    fields = {"m", "scheme", "a_delay", "times", "coefficients", "A", "B"}
    extra = set(config) - fields
    if extra:
        raise ValueError("未知字段 " + ", ".join(sorted(extra)))
    m = config.get("m")
    if type(m) is not int or not 2 <= m <= 6:
        raise ValueError("m 须为 2 至 6 的整数")
    order = order_for(m, config.get("scheme", "ptm"))
    times = schedule(config, order)
    coeff = config.get("coefficients")
    if not isinstance(coeff, list) or not coeff:
        raise ValueError("coefficients 须从常数项起按升幂填写，至少一项")
    coeff = [rational(x) for x in coeff]
    lengths = {block: rational(config.get(block, 0)) for block in "AB"}
    rows = [{"i": i, "block": block, "t": t, "reading": lengths[block] + polynomial(coeff, t)}
            for i, (block, t) in enumerate(zip(order, times))]
    readings = {block: [row["reading"] for row in rows if row["block"] == block] for block in "AB"}
    means = {block: sum(values) / len(values) for block, values in readings.items()}
    estimate = means["A"] - means["B"]
    truth = lengths["A"] - lengths["B"]
    observed = estimate - truth
    group_size = len(order) // 2
    moments = []
    for k in range(max(m + 1, len(coeff))):
        a, b = (sum(t**k for t, label in zip(times, order) if label == block) for block in "AB")
        contrast = (a - b) / group_size
        c = coeff[k] if k < len(coeff) else F(0)
        moments.append({"k": k, "sum_A": a, "sum_B": b, "raw_difference": a-b,
                        "mean_difference": contrast, "coefficient": c, "bias_term": c * contrast})
    first = next((r["k"] for r in moments if r["mean_difference"]), None)
    predicted = sum(r["bias_term"] for r in moments)
    return {"order": order, "group_size": group_size, "readings": rows, "moments": moments,
            "tested_through": len(moments)-1, "first_nonzero": first,
            "means": means, "true_A_minus_B": truth, "estimated_A_minus_B": estimate,
            "observed_bias": observed, "predicted_bias": predicted, "certificate_matches": observed == predicted}


def fraction_text(value):
    """以完整十进制输出整数分子、分母，不受 int 转串位数上限影响。"""
    if not isinstance(value, F):
        raise TypeError(f"无法编码 {type(value).__name__}")
    numerator = str(Decimal(value.numerator))
    if value.denominator == 1:
        return numerator
    return numerator + "/" + str(Decimal(value.denominator))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="单组实验的 JSON 输入")
    args = parser.parse_args()
    try:
        with args.config.open(encoding="utf-8") as handle:
            config = json.load(handle, parse_float=Decimal)
        report = analyze(config)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"输入错误：{exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2, default=fraction_text))
    return 0 if report["certificate_matches"] else 1


if __name__ == "__main__":
    sys.exit(main())
