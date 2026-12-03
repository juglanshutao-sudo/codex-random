"""Exact integer-minute origin, local-mean-date almanac and transfer certificates."""
import argparse
import itertools
import json
import sys
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN = timedelta(minutes=1)
FMT = "%Y-%m-%d %H:%M"
CLOCKS = {"rail":"铁路时", "mean":"地方平时", "sun":"地方视时"}


def parse(stamp):
    return datetime.strptime(stamp, FMT)


def show(moment):
    return moment.strftime(FMT)


def offset(line, station):
    diff = (Decimal(str(line["stations"][station]["lon"])) -
            Decimal(str(line["reference_longitude"]))) * 4
    if not diff.is_finite() or diff != int(diff):
        raise ValueError("经度差须对应整数分钟")
    return int(diff)


def clock_at(line, station, clock, rail):
    if clock == "rail":
        return rail
    mean = rail + offset(line, station) * MIN
    if clock == "mean":
        return mean
    if clock == "sun":
        return mean + line["equation"][mean.date().isoformat()] * MIN
    raise ValueError("未知钟源")


def inverse(line, clue):
    clock = clue["clock"]
    reading = parse(clue["stamp"])
    err = clue["error"]
    if not isinstance(err, int) or not 0 <= err <= 60:
        raise ValueError("读数误差须为 0 至 60 个整数分钟")
    delta = 0 if clock == "rail" else offset(line, clue["station"])
    shifts = set(line["equation"].values()) if clock == "sun" else {0}
    candidates = set()
    for minute in range(-err, err + 1):
        target = reading + minute * MIN
        for shift in shifts:
            rail = target - (delta + shift) * MIN
            mean = rail + delta * MIN
            if clock == "sun" and mean.date().isoformat() not in line["equation"]:
                continue
            if clock_at(line, clue["station"], clock, rail) == target:
                candidates.add(rail)
    if not candidates:
        raise ValueError("此读数没有可用的历日匹配，请检查时差表与日期")
    return sorted(candidates)


def minutes(end, start):
    return (end - start) // MIN


def solve(line, case):
    if line.get("reference_longitude") is None or not line.get("anchor"):
        raise ValueError("证据不足：缺少铁路时基准或校钟锚点")
    clues = case["clues"]
    moments = {role:inverse(line, c) for role,c in clues.items()}
    labels = list(moments)
    worlds = [dict(zip(labels,values)) for values in itertools.product(*moments.values())]
    results = []
    for first, second in itertools.product(case["first"], case["second"]):
        dep1, dep2 = parse(first[1]), parse(second[1])
        arr1, arr2 = dep1 + first[2]*MIN, dep2 + second[2]*MIN
        margins = []
        for world in worlds:
            row = {
                "装车":minutes(dep1, world["ready"]) - case["walk"],
                "换乘":minutes(dep2, arr1) - case["transfer"],
                "交付":minutes(world["deadline"], arr2),
            }
            if "gate" in world:
                row["发签"] = minutes(dep2, world["gate"])
            margins.append(row)
        count = sum(all(n >= 0 for n in row.values()) for row in margins)
        results.append({
            "pair":[first[0],second[0]],
            "timeline":list(map(show,[dep1,arr1,dep2,arr2])),
            "success":count, "worlds":len(worlds),
            "grade":"稳妥" if count==len(worlds) else ("有条件" if count else "不可行"),
            "margins":{k:[min(m[k] for m in margins),max(m[k] for m in margins)] for k in margins[0]},
        })
    conversions = {}
    for role, vals in moments.items():
        clue = clues[role]
        conversions[role] = {
            "clock":clue["clock"], "read":clue["stamp"], "rail":list(map(show,vals)),
            "offset":0 if clue["clock"] == "rail" else offset(line,clue["station"]),
            "equation":sorted({line["equation"][(v + offset(line,clue["station"])*MIN).date().isoformat()]
                               for v in vals}) if clue["clock"] == "sun" else []
        }
    return {"case":case["id"], "evidence":conversions, "routes":results,
            "walk":case["walk"], "platform_ready":list(map(show,[r + case["walk"]*MIN for r in moments["ready"]]))}


def load(path=ROOT / "data/line.json"):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description="校时簿 · 逐案验算所有车次与分钟余量")
    parser.add_argument("case", choices=["day","night"])
    parser.add_argument("trains", nargs="*", help="顺序输入两段车次，可选")
    parser.add_argument("--data", type=Path, default=ROOT/"data/line.json")
    args = parser.parse_args()
    try:
        line = load(args.data)
        case = next(c for c in line["cases"] if c["id"] == args.case)
        result = solve(line,case)
        if args.trains:
            routes = [r for r in result["routes"] if r["pair"] == args.trains]
            if not routes:
                raise ValueError("行车簿中查不到这组接力，请依次提供两段车次")
            result["routes"] = routes
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (KeyError, ValueError, OSError, StopIteration, TypeError, ArithmeticError) as exc:
        parser.exit(2, f"无法验算：{exc}\n")


if __name__ == "__main__":
    main()
