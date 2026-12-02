"""Temperature-factor model. History holds original thermometer readings and units."""
import math
import re
from datetime import date
from statistics import median

MODES = ("straight", "preferment")
ORIGINS = ("local", "published-example", "reported-bake", "constructed")
LABELS = {"room": "室温", "flour": "粉温", "preferment": "种温", "actual": "出缸温度", "water": "用水"}
ORIGIN_LABELS = dict(zip(ORIGINS, ("本店实测", "出版算例", "作者报告的试拌", "构造演练")))


def require_text(value, name):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"{name} 需要非空的单行文字")
    return value


def key(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", value):
        raise ValueError("ID 请用 1–80 个英文字母、数字、点、短横线或下划线，以字母或数字开头")
    return value


def choice(value, allowed, name):
    if value not in allowed:
        raise ValueError(f"{name} 可选值为 {', '.join(allowed)}")
    return value


def fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("需要 JSON 对象")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing:
        raise ValueError("缺少字段 " + ", ".join(sorted(missing)))
    if extra:
        raise ValueError("未知字段 " + ", ".join(sorted(extra)))


def profile(obj):
    fields(obj, ("id", "recipe", "mode", "mixer", "schedule", "load", "origin"))
    key(obj["id"])
    choice(obj["mode"], MODES, "mode")
    choice(obj["origin"], ORIGINS, "origin")
    for name in ("recipe", "mixer", "schedule", "load"):
        require_text(obj[name], name)
    return obj


def number(value, name):
    if type(value) not in (float, int):
        raise ValueError(f"{name} 需要数值")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        raise ValueError(f"{name} 需要有限数值")
    return value


def absolute_c(value, unit):
    choice(unit, ("C", "F"), "unit")
    number(value, "温度")
    result = value if unit == "C" else (value - 32) / 1.8
    if result < -273.150000001:
        raise ValueError("温度低于绝对零度，请检查单位")
    return result


def absolute(value_c, unit):
    return value_c if unit == "C" else value_c * 1.8 + 32


def difference(delta_c, unit):
    return delta_c if unit == "C" else delta_c * 1.8


def readings(mode, data, unit):
    factors = ["room", "flour"]
    if mode == "preferment":
        factors.append("preferment")
    for name in factors:
        if data.get(name) is None:
            raise ValueError(f"该工艺需要 {LABELS[name]} ({name})")
    if mode == "straight" and data.get("preferment") is not None:
        raise ValueError("直揉工艺没有种温，请检查工艺或移除 preferment")
    return {name: absolute_c(data[name], unit) for name in factors}


def run_record(obj, mode):
    fields(obj, ("id", "room", "flour", "water", "actual", "unit"), ("preferment", "on", "note"))
    key(obj["id"])
    if "on" in obj:
        require_text(obj["on"], "on")
        if date.fromisoformat(obj["on"]).isoformat() != obj["on"]:
            raise ValueError("日期请用 YYYY-MM-DD")
    if "note" in obj:
        require_text(obj["note"], "note")
    if "preferment" in obj and obj["preferment"] is None:
        raise ValueError("请填入数值，直揉记录可省略 preferment")
    friction(obj, mode)
    return obj


def friction(row, mode):
    unit = row["unit"]
    inputs = readings(mode, row, unit)
    water, actual = (absolute_c(row[k], unit) for k in ("water", "actual"))
    return number((len(inputs) + 1) * actual - sum(inputs.values()) - water, "摩擦因子")


def clean(value):
    return round(number(value, "计算结果"), 8) + 0.0


def outside(x, lo, hi):
    # Compare physical readings before rounding. Allow only arithmetic noise.
    return x < lo - 1e-8 or x > hi + 1e-8


def plan(group, runs, inputs, unit, available=None):
    known = readings(group["mode"], inputs, unit)
    target = absolute_c(inputs["target"], unit)
    if not runs:
        raise ValueError(f"工艺 {group['id']} 暂无历史记录。先用 record 记入一锅实测值。")
    availability = None
    if available is not None:
        low, high = [absolute_c(v, unit) for v in available]
        if high < low:
            raise ValueError("可用水温下限大于上限，请按从低到高输入")
        availability = (low, high)
    factors = [friction(row, group["mode"]) for row in runs]
    factor = median(factors)
    base = (len(known) + 1) * target - sum(known.values())
    water = base - factor
    lower, upper = base - max(factors), base - min(factors)
    to_temp = lambda x: clean(absolute(x, unit))
    to_delta = lambda x: clean(difference(x, unit))
    envelope = {}
    extrapolated = []
    for name, proposed in {**known, "actual": target, "water": water}.items():
        values = [absolute_c(row[name], row["unit"]) for row in runs]
        lo, hi = min(values), max(values)
        envelope[name] = [to_temp(lo), to_temp(hi)]
        if outside(proposed, lo, hi):
            extrapolated.append(name)
    supply = None
    if availability:
        lo, hi = availability
        status = "below" if water < lo - 1e-8 else "above" if water > hi + 1e-8 else "within"
        supply = {"range": list(available), "median_status": status,
                  "envelope_fits": not outside(lower, lo, hi) and not outside(upper, lo, hi)}
    return {"profile": group, "unit": unit, "conditions": inputs, "sample_count": len(runs),
            "factors": [{"id": r["id"], "delta": to_delta(v)} for r, v in zip(runs, factors)],
            "factor_median_delta": to_delta(factor), "factor_range_delta": [to_delta(min(factors)), to_delta(max(factors))],
            "water": to_temp(water), "water_range": [to_temp(lower), to_temp(upper)],
            "observed": envelope, "extrapolated": extrapolated, "availability": supply}


def fmt(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


def ticket(report):
    g, u = report["profile"], report["unit"]
    temp = lambda v: f"{fmt(v)} °{u}"
    delta = lambda v: f"{fmt(v)} Δ°{u}"
    span = lambda vs, f: " – ".join(f(v) for v in vs)
    mode = "直揉 · 三因素" if g["mode"] == "straight" else "预发酵种 · 四因素"
    conditions = report["conditions"]
    lines = [f"下一锅用水单   {g['recipe']}", f"{g['id']}  /  {mode}  /  {ORIGIN_LABELS[g['origin']]}",
             f"{g['mixer']} · {g['schedule']} · {g['load']}", "",
             f"建议用水   {temp(report['water'])}", f"历史因子对应水温   {span(report['water_range'], temp)}",
             f"目标出缸   {temp(conditions['target'])}  |  " +
             "  ".join(f"{LABELS[k]} {temp(v)}" for k,v in conditions.items() if k != "target")]
    supply = report["availability"]
    if supply:
        verdict = {"below": "所需水温低于可用下限", "above": "所需水温高于可用上限", "within": "建议值在可用范围内"}
        lines.append(f"可用水温   {span(supply['range'],temp)}  |  {verdict[supply['median_status']]}")
        if not supply["envelope_fits"]:
            lines.append("           历史因子对应的部分或全部水温超出供应范围。")
    n = report["sample_count"]
    lines.extend(["", f"工艺记录   {n} 锅  |  因子中位数 {delta(report['factor_median_delta'])}",
                  f"因子范围   {span(report['factor_range_delta'], delta)}"])
    lines.extend(f"  {r['id']}   {delta(r['delta'])}" for r in report["factors"])
    if n == 1:
        lines.append("仅一锅可参考，尚无批间变化可估。")
    else:
        lines.append("水温区间取自已记录因子的两端，未来批次可能超出。")
    for name in report["extrapolated"]:
        label = "目标出缸" if name == "actual" else "建议用水" if name == "water" else LABELS[name]
        lines.append(f"外推   {label}超出该工艺历史范围 {span(report['observed'][name], temp)}")
    return "\n".join(lines)
