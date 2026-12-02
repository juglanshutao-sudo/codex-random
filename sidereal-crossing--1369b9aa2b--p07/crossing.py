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
CAUTION = "重复性只描述已采纳各次结果的散布。持续偏心、钟差、折射或赤纬误差仍可使视场估计偏移。"


def number(raw, label):
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"{label}应为十进制数") from None
    if not math.isfinite(value):
        raise ValueError(f"{label}必须为有限数")
    return value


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


def read_ledger(data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if not reader.fieldnames or sorted(reader.fieldnames) != sorted(COLUMNS):
        raise ValueError("表头应含且仅含以下字段，各一次：" + ",".join(COLUMNS))
    groups = {}
    ids = set()
    for raw in reader:
        if None in raw or None in raw.values():
            raise ValueError(f"第 {reader.line_num} 行字段数与表头不符")
        ident = raw["id"].strip()
        if ident and ident in ids:
            raise ValueError(f"第 {reader.line_num} 行的 id 重复：{ident}")
        ids.add(ident)
        key = tuple(raw[name].strip() for name in OPTICS)
        groups.setdefault(key, []).append(reduce_row(raw, reader.line_num))

    cards = []
    for optics, entries in groups.items():
        widths = [e["width_arcmin"] for e in entries if e["state"] == "used"]
        count = len(widths)
        cards.append(dict(setup=dict(zip(OPTICS, optics)), rows=entries,
                          state=("empty" if not count else "single" if count == 1 else "repeat"),
                          used=count, total=len(entries),
                          mean_arcmin=statistics.mean(widths) if count else None,
                          sample_sd_arcmin=statistics.stdev(widths) if count >= 2 else None,
                          min_arcmin=min(widths) if count else None,
                          max_arcmin=max(widths) if count else None))
    return dict(schema="sidereal-crossing/1", input_sha256=hashlib.sha256(data).hexdigest(),
                sidereal_day_s=DAY_S, units="arcmin", caution=CAUTION, cards=cards)


def text_cards(report):
    lines = ["目镜漂移标定簿", "输入 SHA-256  " + report["input_sha256"]]
    if not report["cards"]:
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
    return "\n".join(lines + ["", report["caution"]])


def main(argv=None):
    p = argparse.ArgumentParser(description="将无跟踪的恒星过场秒数换算为每套目镜组合的真视场标定卡")
    p.add_argument("file", type=Path, help="UTF-8 CSV 过场记录")
    p.add_argument("--json", action="store_true", help="输出含原始字段与输入指纹的 JSON")
    args = p.parse_args(argv)
    try:
        report = read_ledger(args.file.read_bytes())
    except (OSError, ValueError, csv.Error) as error:
        p.exit(2, f"读取失败：{error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.json else text_cards(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
