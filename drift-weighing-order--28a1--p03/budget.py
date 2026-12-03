"""在给定偏差限内选择二次漂移下的 PTM 排程。"""
import argparse
from decimal import Decimal
import json
from pathlib import Path

from weigh import analyze, fraction_text, order_for, rational


def compare(config):
    required = {"a_delay", "c1", "c2", "tolerance"}
    if not isinstance(config, dict) or set(config) not in (required | {"step"}, required | {"duration"}):
        raise ValueError("需提供 a_delay、c1、c2、tolerance，以及 step 或 duration 之一")
    d, c1, c2, limit = (rational(config[key]) for key in ("a_delay", "c1", "c2", "tolerance"))
    mode = "step" if "step" in config else "duration"
    scale = rational(config[mode])
    if d < 0 or limit < 0 or scale <= 0:
        raise ValueError("偏时与容限须为非负值，间隔或实际首尾时长须为正值")
    rows = []
    choice = None
    for m in range(3,7):
        size = 2**m
        order = order_for(m, "ptm")
        # 第一个 A 晚 d。若末件是 B，实际首尾时长比名义跨度短 d。
        step = scale if mode == "step" else (scale + (d if order[-1] == "B" else 0)) / (size-1)
        row = {"m": m, "step": step, "order": order}
        rows.append(row)
        if d >= step:
            row["status"] = "时刻相撞或倒序"
            continue
        times = [step*i + (d if label == "A" else 0) for i,label in enumerate(order)]
        d2 = d*(size-1)*step + d*d
        predicted = c1*d + c2*d2
        report = analyze({"m": m, "times": list(map(fraction_text, times)),
                          "coefficients": [0, fraction_text(c1), fraction_text(c2)]})
        observed = report["observed_bias"]
        if observed != predicted or not report["certificate_matches"]:
            raise ArithmeticError("解析偏差与测量回放不符")
        within = abs(observed) <= limit
        row.update(duration=times[-1]-times[0], moment_1=d, moment_2=d2, formula_bias=predicted,
                   replay_bias=observed, status="容限内" if within else "超出容限")
        if within and choice is None:
            choice = {"m": m, "order": order, "times": times}
    return {"mode": mode, "tolerance": limit, "candidates": rows, "shortest_within_tolerance": choice}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"), parse_float=Decimal)
        result = compare(config)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"输入错误：{exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2, default=fraction_text))


if __name__ == "__main__":
    main()
