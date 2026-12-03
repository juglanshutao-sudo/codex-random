"""从 MARCXML 导出可复核的连续出版物馆藏声明。Python 3.10+。"""
import argparse
import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass

NS = "{http://www.loc.gov/MARC21/slim}"
MONTHS = "Jan. Feb. Mar. Apr. May June July Aug. Sept. Oct. Nov. Dec.".split()
HEAD = ["记录位置", "001", "状态", "显示", "来源", "$8", "公开说明", "字段依据"]
FORM = {"0": "持有（压缩）", "1": "持有（逐项）", " ": "馆藏（形式未注明）", "4": "未出版"}


@dataclass
class Field:
    tag: str
    pos: int
    ind1: str | None
    ind2: str | None
    subs: list

    def all(self, code):
        return [value for key, value in self.subs if key == code]

    def get(self, code):
        return next(iter(self.all(code)), "")

    @property
    def ref(self):
        return f"{self.tag}@{self.pos}"

    @property
    def valid_indicators(self):
        return all(value is not None and len(value) == 1 for value in (self.ind1, self.ind2))

    def public(self):
        indicators = self.ind1 + self.ind2 if self.valid_indicators else [self.ind1, self.ind2]
        return dict(ref=self.ref, indicators=indicators,
                    subfields=[pair for pair in self.subs if self.tag == "853" or pair[0] != "x"])


def key(raw):
    if not re.fullmatch(r"[0-9]{1,18}(?:\.[0-9]{1,18})?", raw):
        return None
    return tuple(map(int, raw.split(".")))


def visible_caption(label):
    if label == "*" or (label.startswith("(") and label.endswith(")")):
        return ""
    return label


def display(field, caption):
    supported = "abij"
    extras = [k for k, v in field.subs if k in "cdefghklmnoqt" and v]
    if extras:
        raise ValueError("含超出卷期年月范围的子字段 " + ", ".join("$" + k for k in extras))
    for k in supported:
        values = field.all(k)
        caps = caption.all(k)
        if len(values) > 1 or len(caps) > 1:
            raise ValueError("重复的数值或题名 $" + k)
        if values and (not values[0] or not caps or not caps[0]):
            raise ValueError("值或相应题名缺失 $" + k)
    if not (field.get("a") or field.get("i")) or (field.get("b") and not field.get("a")) or (field.get("j") and not field.get("i")):
        raise ValueError("缺少卷期或年代的上一级")

    # DP09 §1.2.1 的两级纯卷期压缩例：只重排已记录的四个端点。
    # 含年代、合期或开放端时保持各层值，避免误配两端。
    if field.ind2 == "0" and not field.get("i") and not field.get("j"):
        ranges = [re.fullmatch(r"([0-9]+)-([0-9]+)", field.get(k)) for k in "ab"]
        if all(ranges) and all(caption.get(k).strip("()").casefold() not in
                               {"year", "month", "season", "day", "week", "quarter"} for k in "ab"):
            labels = [visible_caption(caption.get(k)) for k in "ab"]
            endpoints = [":".join(label + match[i] for label, match in zip(labels, ranges))
                         for i in (1, 2)]
            return "-".join(endpoints)

    enum, dates = [], []
    for k in supported:
        value, label = field.get(k), caption.get(k)
        if not value:
            continue
        term = label.strip("()").casefold()
        if term in {"season", "day", "week", "quarter"}:
            raise ValueError("时间单位超出年/月：" + label)
        if term == "month" and re.fullmatch(r"[0-9]{1,2}", value):
            month = int(value)
            if not 1 <= month <= 12:
                raise ValueError("月份越界：" + value)
            value = MONTHS[month - 1]
        part = visible_caption(label) + value
        (enum if k in "ab" else dates).append(part)
    heading, date = ":".join(enum), ":".join(dates)
    if heading and date:
        return f"{heading}({date})"
    return heading or date


def coded_statement(field, captions):
    """同一判断同时控制公开显示和数值中断的端点资格。"""
    if not field.valid_indicators:
        return "待核", "863 的指示符无效"
    if field.ind2 in {"2", "3"}:
        return "待核", "须用 866 文字显示，未找到适用的 866"
    if field.ind2 not in FORM:
        return "待核", "未知的 863 第二指示符"
    if len(captions) != 1:
        return "待核", "未找到唯一的 853 题名"
    if not captions[0].valid_indicators:
        return "待核", "对应的 853 指示符无效"
    try:
        return FORM[field.ind2], display(field, captions[0])
    except ValueError as err:
        return "待核", str(err)


def bounded_gap(left, right, caption):
    """单层整数编号，或两端显式使用同一纯年份字段时，计算中间范围。"""
    fields = (left, right)
    code = "a" if any(f.all("a") for f in fields) else "i"
    label = caption.get(code)
    year_only = label.strip("()").casefold() == "year" and all(
        not any(f.all(k) for k in "abij" if k != code) for f in fields)
    if not year_only and (code != "a" or not visible_caption(label)):
        return ""
    digits = r"[0-9]{4}" if year_only else r"0|[1-9][0-9]{0,11}"
    pattern = rf"({digits})(?:-({digits}))?"
    endpoints = []
    for f in fields:
        if any(f.all(k) for k in "bcdefght") or len(f.all(code)) != 1:
            return ""
        m = re.fullmatch(pattern, f.get(code))
        if not m:
            return ""
        begin, end = int(m[1]), int(m[2] or m[1])
        if begin > end:
            return ""
        endpoints.append((begin, end))
    lo, hi = endpoints[0][1] + 1, endpoints[1][0] - 1
    if hi < lo:
        return ""
    if year_only:
        return f"{lo:04d}年" if hi == lo else f"{lo:04d}-{hi:04d}年"
    return label + (str(lo) if hi == lo else f"{lo}-{hi}")


def analyze(record, position, prefix):
    rid = record.findtext(f"{prefix}controlfield[@tag='001']", default="（缺 001）")
    fields = [Field(n.get("tag", ""), i, n.get("ind1"), n.get("ind2"),
                    [(s.get("code", ""), s.text or "") for s in n.findall(prefix + "subfield")])
              for i, n in enumerate(record.findall(prefix + "datafield"), 1)]
    rows = []
    def add(status, message, *refs, notes=""):
        rows.append([position, rid, status, message, " + ".join(f.ref for f in refs),
                     " | ".join(",".join(f.all("8")) or "∅" for f in refs), notes,
                     json.dumps([f.public() for f in refs], ensure_ascii=False, separators=(",", ":"))])

    captions, holdings, texts = defaultdict(list), defaultdict(list), defaultdict(list)
    for f in fields:
        if f.tag in {"864", "865", "867", "868"}:
            add("待核", "补编或索引，请查相应的馆藏声明", f)
            continue
        if f.tag not in {"853", "863", "866"}:
            continue
        if not f.valid_indicators:
            add("待核", "ind1 和 ind2 必须各占一个字符；空白应为一个空格", f)
            if f.tag == "866":
                continue
        keys = [key(link) for link in f.all("8")]
        if not keys or None in keys or (f.tag != "866" and len(keys) != 1):
            add("待核", "$8 缺失、重复或格式不支持", f)
            continue
        group = keys[0][0]
        if f.tag == "866":
            if len(set(keys)) != len(keys) or (len(keys) > 1 and ((0,) in keys or any(len(k) != 1 for k in keys))):
                add("待核", "866 的多个关联范围无法消歧", f)
                continue
            groups = sorted(k[0] for k in keys)
            if groups[-1] - groups[0] + 1 != len(groups):
                add("待核", "同一 866 重复 $8 的组号必须连续", f)
                continue
            for k in keys:
                texts[k].append(f)
        elif f.tag == "853" and len(keys[0]) == 1 and group:
            captions[group].append(f)
        elif f.tag == "863" and len(keys[0]) == 2 and group:
            holdings[group].append((keys[0][1], f))
        else:
            add("待核", "$8 的关联号或序号不适用于该字段", f)

    emitted = set()
    def emit_text(f, targets):
        if f.pos in emitted:
            return
        emitted.add(f.pos)
        if len(f.all("a")) != 1 or not f.get("a").strip():
            add("待核", "866 缺少唯一的文字声明 $a", f, *targets)
        else:
            notes = [n for part in [f, *targets] for n in part.all("z")]
            add("文字馆藏", f.get("a"), f, *targets, notes=" / ".join(dict.fromkeys(notes)))

    keys_in_use = {(g, s) for g, fs in holdings.items() for s, _ in fs}
    def covers(f, k):
        keys = [key(s) for s in f.all("8")]
        return (0,) in keys or k[:1] in keys or k in keys

    def emit_candidate(f):
        targets = [item for g, fs in sorted(holdings.items()) for s, item in sorted(fs, key=lambda x: x[0])
                   if covers(f, (g, s))]
        emit_text(f, targets)

    # 重叠的文字范围不能择一当成已核定的馆藏。全局范围也涵盖独立 866。
    conflicting = set()
    for k in keys_in_use | {k for k in texts if len(k) == 1}:
        scopes = {(0,), k[:1], k}
        matches = {t.pos for scope in scopes for t in texts.get(scope, [])}
        if len(matches) > 1:
            conflicting.update(matches)

    for group in sorted(set(holdings) | {k[0] for k in texts}):
        batch = sorted(holdings[group], key=lambda item: item[0])
        counts = Counter(s for s, _ in batch)
        caps = captions[group]
        if not batch:
            for t in texts.get((group,), []):
                if t.pos in conflicting:
                    add("待核", "866 文字显示范围重叠", t)
                else:
                    emit_candidate(t)
            continue
        coded = {f.pos: coded_statement(f, caps) for _, f in batch}
        for idx, (seq, f) in enumerate(batch):
            k = (group, seq)
            notes = " / ".join(f.all("z"))
            candidates = {t.pos: t for scope in [(0,), (group,), k] for t in texts.get(scope, [])}
            if counts[seq] > 1:
                add("待核", "同一关联组有重复序号", f)
            elif any(pos in conflicting for pos in candidates):
                add("待核", "多条 866 文字显示范围重叠", f, *candidates.values())
            elif candidates:
                emit_candidate(next(iter(candidates.values())))
            elif f.valid_indicators:
                status, message = coded[f.pos]
                refs = [f] if f.ind2 in {"2", "3"} or f.ind2 not in FORM else [f, *caps]
                add(status, message, *refs, notes=notes)
            if not f.all("w") or texts.get((0,)) or texts.get((group,)):
                continue
            brk = f.get("w")
            if len(f.all("w")) != 1 or brk not in {"g", "n"}:
                add("待核", "无效的中断码 $w", f)
                continue
            if idx + 1 == len(batch) or counts[seq] > 1 or counts[batch[idx + 1][0]] > 1:
                add("待核", "已标中断 $w=" + brk + "，后界缺失或序号不唯一", f)
                continue
            s2, after = batch[idx + 1]
            span = ""
            if (not candidates and not texts.get((group, s2))
                    and coded[f.pos][0] != "待核" and coded[after.pos][0] != "待核"):
                span = bounded_gap(f, after, caps[0])
            if brk == "g":
                status, detail = "馆藏缺口", "原因也可能不详"
            else:
                status, detail = "非馆藏缺口", "未出版或编号不连续"
            add(status, span or "两条记录之间（卷期未定）", f, after, *caps,
                notes=f"$w={brk}；{detail}" + ("；据相邻整数端点计算" if span else ""))

    for k, candidates in texts.items():
        if len(k) == 2 and k not in keys_in_use:
            for f in candidates:
                add("待核", "逐条关联的 866 缺少对应 863", f)
    if not rows:
        add("待核", "没有可显示的基本单元馆藏字段")
    return rows


def read_records(path):
    root = ET.parse(path).getroot()
    prefix = NS if root.tag.startswith(NS) else ""
    if root.tag == prefix + "record":
        records = [root]
    elif root.tag == prefix + "collection":
        records = root.findall(prefix + "record")
    else:
        raise ValueError("根元素须为 MARCXML record 或 collection")
    if not records:
        raise ValueError("集合中没有 MARCXML record")
    return records, prefix


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", help="MARCXML 记录或集合")
    parser.add_argument("--record", metavar="001", help="只处理此控制号")
    parser.add_argument("--format", choices=["text", "csv"], default="text", help="可打印文本或字段依据 CSV")
    args = parser.parse_args()
    try:
        records, prefix = read_records(args.xml)
        groups = [analyze(r, p, prefix) for p, r in enumerate(records, 1)
                  if args.record is None or r.findtext(f"{prefix}controlfield[@tag='001']") == args.record]
        if not groups:
            raise ValueError("未找到指定 001：" + args.record)
    except (ET.ParseError, OSError, ValueError) as err:
        parser.exit(2, f"读取失败：{err}\n")
    if args.format == "csv":
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(HEAD)
        for group in groups:
            out.writerows(group)
    else:
        for rows in groups:
            print(f"馆际互借 · 卷期馆藏单    记录 {rows[0][0]} / {rows[0][1]}")
            for audit in (False, True):
                part = [r for r in rows if (r[2] == "待核") == audit]
                if not part:
                    continue
                print("待馆员复核" if audit else "馆藏声明")
                for _, _, status, msg, refs, links, notes, _ in part:
                    print(f"  {status}  {msg}    [{refs}；$8 {links}]")
                    if notes:
                        print("    " + notes)
            print()


if __name__ == "__main__":
    main()
