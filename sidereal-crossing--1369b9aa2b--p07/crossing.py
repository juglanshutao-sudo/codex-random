"""Offline eyepiece transit ledger. Python 3.8+ standard library."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import sys

DAY_S = 86164.0905
COLUMNS = "id telescope eyepiece accessories star dec_deg seconds decision note".split()
OPTICS = ("telescope", "eyepiece", "accessories")
UNKNOWN_OPTICS = {"", "?", "未知", "不详", "未注明", "unknown"}
CAUTION = "重复性只描述已采纳各次结果的散布。持续偏心、钟差、折射或赤纬误差仍可使视场估计偏移。"


def number(raw, label):
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"{label}应为十进制数") from None
    if not math.isfinite(value):
        raise ValueError(f"{label}必须为有限数")
    return value


def diameter_arcmin(star_dec, axis_dec, half_hour_angle):
    # Haversine distance between the optical axis and one field edge, doubled.
    hav = (math.sin((star_dec - axis_dec) / 2)**2
           + math.cos(star_dec) * math.cos(axis_dec) * math.sin(half_hour_angle / 2)**2)
    return 240 * math.degrees(math.asin(math.sqrt(min(1.0, max(0.0, hav)))))


def geometry(dec_deg, elapsed, width, bound):
    star = math.radians(dec_deg)
    h = math.pi * elapsed / DAY_S
    centered = diameter_arcmin(star, star, h)
    result = dict(centered_diameter_arcmin=centered, linear_minus_centered_arcsec=(width-centered)*60,
                  offset_interval_arcmin=None, status="no_offset_bound")
    if bound is None:
        return result

    # The sphere itself limits the possible declination of the optical axis.
    spread = math.radians(bound / 60)
    low = max(-math.pi/2, star-spread)
    high = min(math.pi/2, star+spread)
    closest = math.atan2(math.sin(star), math.cos(star) * math.cos(h))
    closest = min(high, max(low, closest))
    lower_diameter = diameter_arcmin(star, closest, h)
    upper_diameter = max(diameter_arcmin(star, low, h), diameter_arcmin(star, high, h))
    if upper_diameter >= 180*60 - 1e-10:
        result["status"] = "field_reaches_hemisphere"
    else:
        result.update(offset_interval_arcmin=[lower_diameter, upper_diameter], status="bounded")
    return result


def common_diameter(entries):
    if not entries:
        return dict(status="no_used_rows", interval_arcmin=None)
    ranges = [e["geometry"]["offset_interval_arcmin"] for e in entries]
    if any(pair is None for pair in ranges):
        return dict(status="unavailable", interval_arcmin=None)
    lower = max(pair[0] for pair in ranges)
    upper = min(pair[1] for pair in ranges)
    if lower > upper:
        if math.isclose(lower, upper, rel_tol=1e-14, abs_tol=1e-12):
            return dict(status="touching_at_numeric_precision", interval_arcmin=[upper, lower])
        return dict(status="inconsistent", interval_arcmin=None, gap_arcmin=lower-upper)
    return dict(status="compatible", interval_arcmin=[lower, upper])


def reduce_row(raw, end_line):
    row = {key: value.strip() for key, value in raw.items()}
    result = dict(raw=raw, csv_end_line=end_line, state="invalid", reason="",
                  width_arcmin=None, cautions=[])
    try:
        for key in ("id", "telescope", "eyepiece", "star"):
            if not row[key]:
                raise ValueError(f"缺少 {key}")
        if row["decision"] not in ("keep", "exclude"):
            raise ValueError("decision 请选择 keep 或 exclude")
        if row["decision"] == "exclude" and not row["note"]:
            raise ValueError("剔除观测需要在 note 中注明理由")
        dec = number(row["dec_deg"], "赤纬")
        elapsed = number(row["seconds"], "计时")
        if not -90 <= dec <= 90:
            raise ValueError("赤纬应介于 −90° 与 +90°")
        if elapsed <= 0:
            raise ValueError("时长应为正；复核秒表或重新观测")
        if abs(dec) >= 80:
            result.update(state="out_of_scope", reason="近极目标；请选择 |赤纬| < 80° 的恒星")
            return result
        if elapsed > DAY_S / 24:
            result.update(state="out_of_scope", reason="时角跨度超过 15°；请复核单位或改用较窄视场")
            return result
        width = elapsed * (21600 / DAY_S) * math.cos(math.radians(dec))
        result["width_arcmin"] = width
        if elapsed < 5:
            result["cautions"].append("穿越少于 5 秒，反应延迟可能占显著比例")
        if row["decision"] == "exclude":
            result.update(state="excluded", reason=row["note"])
        else:
            result.update(state="used", reason=row["note"])
    except ValueError as error:
        result["reason"] = str(error)
    return result


def read_ledger(data, center_bound_arcmin=None):
    if center_bound_arcmin is not None:
        if not math.isfinite(center_bound_arcmin) or not 0 <= center_bound_arcmin <= 5400:
            raise ValueError("中心偏差上限须为 0 到 5400 之间的有限角分数")
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if not reader.fieldnames or sorted(reader.fieldnames) != sorted(COLUMNS):
        raise ValueError("表头应含且仅含以下字段，各一次：" + ",".join(COLUMNS))
    groups = {}
    unassigned = []
    ids = set()
    for raw in reader:
        if None in raw or None in raw.values():
            raise ValueError(f"第 {reader.line_num} 行字段数与表头不符")
        ident = raw["id"].strip()
        if ident and ident in ids:
            raise ValueError(f"第 {reader.line_num} 行的 id 重复：{ident}")
        ids.add(ident)
        key = tuple(raw[name].strip() for name in OPTICS)
        entry = reduce_row(raw, reader.line_num)
        missing = [name for name, value in zip(OPTICS, key) if value.casefold() in UNKNOWN_OPTICS]
        if missing:
            entry.update(state="invalid", width_arcmin=None,
                         reason="光路待补：" + "、".join(missing) + "；确认无配件可填「无」")
            unassigned.append(entry)
        else:
            groups.setdefault(key, []).append(entry)

    cards = []
    for optics, entries in groups.items():
        used_entries = [e for e in entries if e["state"] == "used"]
        for e in used_entries:
            r = e["raw"]
            e["geometry"] = geometry(float(r["dec_deg"]), float(r["seconds"]),
                                     e["width_arcmin"], center_bound_arcmin)
        widths = [e["width_arcmin"] for e in used_entries]
        count = len(widths)
        cards.append(dict(setup=dict(zip(OPTICS, optics)), rows=entries,
                          state=("empty" if not count else "single" if count == 1 else "repeat"),
                          used=count, total=len(entries),
                          common_diameter=common_diameter(used_entries),
                          mean_arcmin=statistics.mean(widths) if count else None,
                          sample_sd_arcmin=statistics.stdev(widths) if count >= 2 else None,
                          min_arcmin=min(widths) if count else None,
                          max_arcmin=max(widths) if count else None))
    return dict(schema="sidereal-crossing/3", input_sha256=hashlib.sha256(data).hexdigest(),
                sidereal_day_s=DAY_S, units="arcmin", center_bound_arcmin=center_bound_arcmin,
                geometry_assumptions="圆形视场、固定光轴、恒星恒赤纬、入口出口关于光轴时角对称；计时与赤纬视为已知。中心偏差为时段中点时光轴与恒星的赤纬差绝对值。", caution=CAUTION, cards=cards, unassigned=unassigned)


def text_cards(report):
    lines = ["目镜漂移标定簿", "输入 SHA-256  " + report["input_sha256"]]
    if not report["cards"] and not report["unassigned"]:
        lines.append("尚无观测行。保留表头，录入第一次穿越。")
    labels = dict(used="采纳", excluded="人工剔除", invalid="需更正", out_of_scope="超出范围")
    for card in report["cards"]:
        setup = card["setup"]
        lines.extend(["", " / ".join(setup[k] or "（未注明）" for k in OPTICS),
                      f"采纳 {card['used']} / {card['total']} 次"])
        mean = card["mean_arcmin"]
        if mean is None:
            lines.append("暂无有效直径；检查下列原始行后重测。")
        else:
            lines.append(f"真视场直径  {mean:.2f}′  ({mean/60:.3f}°)")
            if card["state"] == "single":
                lines.append("仅一次计时，重复性待测。")
            else:
                lines.append(f"样本标准差  {card['sample_sd_arcmin']:.3f}′    "
                             f"范围  {card['min_arcmin']:.2f}–{card['max_arcmin']:.2f}′")
        for e in card["rows"]:
            r = e["raw"]
            width = "—" if e["width_arcmin"] is None else f"{e['width_arcmin']:.3f}′"
            lines.append(f"  {r['id']}  {r['star']}  δ={r['dec_deg']}°  "
                         f"{r['seconds']} s  {width}  [{labels[e['state']]}] {e['reason']}")
            lines.extend("    " + note for note in e["cautions"])
            if "geometry" in e:
                g = e["geometry"]
                lines.append(f"    假设穿过中心：球面直径 {g['centered_diameter_arcmin']:.6f}′，"
                             f"小角公式减球面值 {g['linear_minus_centered_arcsec']:+.6f}″")
                interval = g["offset_interval_arcmin"]
                if interval is not None:
                    lines.append(f"    允许偏心的直径范围约 {interval[0]:.5f}–{interval[1]:.5f}′")
                elif g["status"] == "field_reaches_hemisphere":
                    lines.append("    假设允许视场覆盖半球，超出目镜模型范围。")
        if report["center_bound_arcmin"] is not None:
            common = card["common_diameter"]
            lines.append(f"中点偏心假设 ≤ {report['center_bound_arcmin']:g}′（绝对赤纬差）")
            if common["interval_arcmin"] is not None:
                low, high = common["interval_arcmin"]
                lines.append(f"采纳各次可共用的直径范围约 {low:.5f}–{high:.5f}′")
            elif common["status"] == "inconsistent":
                lines.append(f"各次直径无交集，间隙 {common['gap_arcmin']:.5f}′；请核查计时和偏心假设。")
            else:
                lines.append("无法给出同一光路的共同范围。")
    if report["unassigned"]:
        lines.extend(["", "光路待补 · 以下原始计时暂缓归组"])
        for entry in report["unassigned"]:
            r = entry["raw"]
            optics = " / ".join(r[k].strip() or "（空白）" for k in OPTICS)
            lines.append(f"  行 {entry['csv_end_line']}  {r['id']}  {optics}  {r['star']}  "
                         f"{r['seconds']} s  {entry['reason']}  {r['note']}")
    return "\n".join(lines + ["", report["caution"]])


def main(argv=None):
    p = argparse.ArgumentParser(description="将无跟踪的恒星过场秒数换算为每套目镜组合的真视场标定卡")
    p.add_argument("file", type=Path, help="UTF-8 CSV 过场记录")
    p.add_argument("--json", action="store_true", help="输出含原始字段与输入指纹的 JSON")
    p.add_argument("--center-bound-arcmin", type=float, metavar="ARCMIN",
                   help="情景分析：输入中点处光轴与恒星的赤纬差上限（角分）；0 表示假设精确过中心")
    args = p.parse_args(argv)
    try:
        report = read_ledger(args.file.read_bytes(), args.center_bound_arcmin)
    except (OSError, ValueError, csv.Error) as error:
        p.exit(2, f"读取失败：{error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.json else text_cards(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
