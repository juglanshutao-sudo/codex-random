"""Render the matched headwind adaptation results as a standalone SVG."""
import argparse
import csv
import math
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET


@dataclass(frozen=True)
class Outcome:
    n: int
    goals: int
    truncated: int
    mean: float


def read_results(folder):
    results = {}
    with (folder / "summary.csv").open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            seed = int(row["seed"]) if row["seed"] else None
            key = (row["method"], seed, int(row["budget"]))
            outcome = Outcome(int(row["n"]), int(row["goals"]), int(row["truncated"]),
                              float(row["mean_capped"]))
            if key in results:
                raise ValueError(f"重复的试验组 {key}")
            if (outcome.n <= 0 or min(outcome.goals, outcome.truncated) < 0
                    or outcome.goals + outcome.truncated != outcome.n
                    or not 0 < outcome.mean <= 200):
                raise ValueError(f"无效的试车结果 {key}: {outcome}")
            results[key] = outcome
    seeds = sorted({seed for method, seed, _ in results if method == "warm"})
    budgets = sorted({budget for method, _, budget in results if method == "warm"})
    expected = {("rule", None, 0)} | {("zero-shot", seed, 0) for seed in seeds}
    expected.update((method, seed, budget) for seed in seeds for budget in budgets
                    for method in ("warm", "cold"))
    if not seeds or 0 not in budgets or expected != set(results):
        raise ValueError("需要完整的逐种子、逐预算冷暖启动结果，以及零样本和顺速度对照")
    if len({outcome.n for outcome in results.values()}) != 1:
        raise ValueError("各组试车起点数必须一致")
    return results, seeds, budgets


INK = "#152f36"
MUTED = "#495e63"
RULE = "#3e5056"
TRACK = "#d5dedd"
METHODS = {"warm": ("暖启动", "#006d72"), "cold": ("冷启动", "#a54b15"),
           "zero-shot": ("原策略", "#63518f")}
LEFT = 42
DATA_X = 292
COLUMN = 316
GOAL_WIDTH = 123
COST_WIDTH = 106
COST_OFFSET = 157


def text(parent, x, y, value, size=18, color=INK, weight=400, anchor="start"):
    label = ET.SubElement(parent, "text", x=str(x), y=str(y), fill=color,
                          attrib={"font-size": str(size), "font-weight": str(weight),
                                  "text-anchor": anchor})
    label.text = value


def rect(parent, x, y, w, h, color):
    ET.SubElement(parent, "rect", x=str(x), y=str(y), width=str(w), height=str(h),
                  fill=color)


def line(parent, x1, y1, x2, y2, color, width=1):
    ET.SubElement(parent, "line", x1=str(x1), y1=str(y1), x2=str(x2), y2=str(y2),
                  stroke=color, attrib={"stroke-width": str(width)})


def mark(parent, x, y, method, color):
    if method == "warm":
        ET.SubElement(parent, "circle", cx=str(x), cy=str(y), r="4.5", fill=color)
    elif method == "cold":
        rect(parent, x-4.5, y-4.5, 9, 9, color)
    else:
        ET.SubElement(parent, "path", d=f"M{x},{y-6} l6,6 -6,6 -6,-6 Z", fill=color)


def result_cell(parent, x, y, method, outcome, rule, floor):
    color = METHODS[method][1]
    # Positions of both reference ticks use the same scales as the observations.
    track_y = y + 13
    text(parent, x, y, f"{outcome.goals} / {outcome.truncated}", 21, color, 700)
    rect(parent, x, track_y-2.5, GOAL_WIDTH, 5, TRACK)
    rect(parent, x, track_y-2.5, GOAL_WIDTH * outcome.goals / outcome.n, 5, color)
    reference_x = x + GOAL_WIDTH * rule.goals / rule.n
    line(parent, reference_x, track_y-6, reference_x, track_y+6, RULE, 1.5)

    x += COST_OFFSET
    text(parent, x, y, f"{outcome.mean:.3f}", 21, color, 700)
    line(parent, x, track_y, x+COST_WIDTH, track_y, TRACK, 2)
    reference_x = x + COST_WIDTH * (rule.mean - floor) / (200 - floor)
    point_x = x + COST_WIDTH * (outcome.mean - floor) / (200 - floor)
    line(parent, reference_x, track_y-6, reference_x, track_y+6, RULE, 1.5)
    mark(parent, point_x, track_y, method, color)


def render(folder, target):
    results, seeds, budgets = read_results(folder)
    rule = results["rule", None, 0]
    floor = min(190, 10 * math.floor(min(o.mean for o in results.values()) / 10))
    width = DATA_X + len(seeds) * COLUMN + 12
    budget_top = 384
    group_height = 111
    foot_y = budget_top + len(budgets) * group_height + 30
    note_y = foot_y + 35
    height = note_y + 93
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(width),
                     height=str(height), viewBox=f"0 0 {width} {height}", role="img",
                     attrib={"aria-labelledby": "title desc", "xml:lang": "zh-CN"})
    ET.SubElement(svg, "title", id="title").text = "旧策略在联合扰动山谷中的适应表现"
    ET.SubElement(svg, "desc", id="desc").text = (
        f"在相同的 {rule.n} 个起点，按种子和目标环境训练步数比较原策略、暖启动和冷启动的"
        "到顶数、截断数与含截断均步。两条量尺上的竖线标出顺速度规则的结果。")
    rect(svg, 0, 0, width, height, "#fcfcf8")
    g = ET.SubElement(svg, "g", attrib={"font-family":
        "'Noto Sans CJK SC','PingFang SC','Microsoft YaHei',sans-serif"})
    text(g, LEFT, 55, "旧策略在联合扰动山谷中的适应表现", 35, weight=700)
    text(g, LEFT, 94, f"加陡并加阻力的山谷  ·  每组从相同的 {rule.n} 个位置静止出发。"
         "暖启动沿用标准山谷的权重，冷启动从零权重开始。", 19, MUTED)

    rect(g, LEFT, 117, width-2*LEFT, 60, "#e7eeea")
    text(g, LEFT+19, 155, "顺速度规则", 22, weight=700)
    text(g, LEFT+169, 155, f"到顶 {rule.goals} / 截断 {rule.truncated}", 21)
    text(g, LEFT+425, 155, f"封顶均步 {rule.mean:.3f}", 21)
    line(g, LEFT+719, 136, LEFT+719, 157, RULE, 2)
    text(g, LEFT+733, 155, "每条量尺的竖线均为此共同参照", 17, MUTED)

    text(g, LEFT, 236, "目标环境", 20, weight=700)
    text(g, LEFT, 264, "训练步数", 20, weight=700)
    text(g, 166, 264, "策略", 19, MUTED)
    for i, seed in enumerate(seeds):
        x = DATA_X + i * COLUMN
        text(g, x, 226, f"种子 {seed}", 26, weight=700)
        line(g, x, 239, x+COST_OFFSET+COST_WIDTH, 239, "#acbcb9")
        text(g, x, 267, "到顶 / 截断", 18, MUTED)
        text(g, x+COST_OFFSET, 267, "封顶均步", 18, MUTED)
    line(g, LEFT, 284, width-LEFT, 284, INK, 1.5)

    text(g, LEFT, 329, "零样本", 22, weight=700)
    text(g, LEFT, 355, "额外训练 0 步", 16, MUTED)
    text(g, 166, 330, "原策略", 20, METHODS["zero-shot"][1], 700)
    for i, seed in enumerate(seeds):
        result_cell(g, DATA_X+i*COLUMN, 326, "zero-shot", results["zero-shot", seed, 0],
                    rule, floor)
    line(g, LEFT, budget_top-13, width-LEFT, budget_top-13, INK, 1.5)

    for j, budget in enumerate(budgets):
        top = budget_top + j*group_height
        if j % 2 == 1:
            rect(g, LEFT-9, top-12, width-2*LEFT+18, group_height, "#edf2ef")
        text(g, LEFT, top+50, f"{budget:,}", 25, weight=700)
        for k, method in enumerate(("warm", "cold")):
            y = top + 23 + k*47
            label, color = METHODS[method]
            text(g, 166, y+3, label, 20, color, 700)
            for i, seed in enumerate(seeds):
                result_cell(g, DATA_X+i*COLUMN, y, method, results[method, seed, budget],
                            rule, floor)
        line(g, LEFT, top+group_height-12, width-LEFT, top+group_height-12, "#b6c5c1")

    text(g, LEFT, foot_y, f"色条为到顶数（满格 {rule.n}），余下为截断数。封顶均步包含全部 "
         f"{rule.n} 局，每个截断计入 200 步。", 18, MUTED)
    text(g, LEFT, foot_y+28, f"均步量尺从 {floor} 到 200 步，标记越靠左，平均用步越少。", 18, MUTED)
    final = {seed: results["warm", seed, budgets[-1]] for seed in seeds}
    most_goals = max(o.goals for o in final.values())
    least_steps = min(o.mean for o in final.values())
    top_goals = "、".join(str(s) for s, o in final.items() if o.goals == most_goals)
    top_steps = "、".join(str(s) for s, o in final.items() if o.mean == least_steps)
    rect(g, LEFT, note_y+16, width-2*LEFT, 57, "#e3eeeb")
    text(g, LEFT+16, note_y+53, f"{budgets[-1]:,} 步暖启动", 21, weight=700)
    text(g, LEFT+223, note_y+53, f"种子 {top_goals} 到顶最多（{most_goals}/{rule.n}），"
         f"种子 {top_steps} 封顶均步最少（{least_steps:.3f} 步）。", 21)

    ET.indent(svg, space="  ")
    ET.ElementTree(svg).write(target, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path, help="含有冻结 summary.csv 的目录")
    parser.add_argument("output", type=Path, help="输出 SVG 文件")
    args = parser.parse_args()
    render(args.data_dir, args.output)
