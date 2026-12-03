#!/usr/bin/env python3
"""Inspect the legal answer space of a static QTI choice item."""
import argparse
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from itertools import combinations
import json
from math import comb
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

NAMESPACE = "http://www.imsglobal.org/xsd/imsqti_v2p1"
TEMPLATE = "http://www.imsglobal.org/question/qti_v2p1/rptemplates/"
MAX_BYTES = 512 * 1024
MAX_CHOICES = 80
MAX_RESPONSES = 65536
ZERO = Decimal(0)


class ItemError(ValueError):
    pass


def tag(name):
    return f"{{{NAMESPACE}}}{name}"


def children(node, name):
    return node.findall(tag(name))


def one(node, name, optional=False):
    found = children(node, name)
    if len(found) == 1:
        return found[0]
    if optional and not found:
        return None
    raise ItemError(f"期望一个 {name}，实际 {len(found)} 个")


def number(raw):
    if raw is None or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?", raw):
        raise ItemError(f"非法有限分值 {raw!r}")
    if len(raw) > 50:
        raise ItemError("分值字面量超过 50 字符")
    try:
        d = Decimal(raw)
    except InvalidOperation as err:
        raise ItemError("分值指数超出支持范围") from err
    if len(d.as_tuple().digits) > 24 or abs(d.as_tuple().exponent) > 24:
        raise ItemError("本工具支持最多 24 位有效数、内部十进制指数绝对值至多 24")
    return d


def format_num(value):
    if value is None:
        return None
    s = format(value, "f")
    return (s.rstrip("0").rstrip(".") if "." in s else s) if value else "0"


def integer(node, name):
    raw = node.get(name, "0").strip()
    if not re.fullmatch(r"[+]?[0-9]{1,8}", raw):
        raise ItemError(f"{name} 必须是至多八位的非负整数")
    return int(raw)


@dataclass
class Item:
    title: str
    identifier: str
    method: str
    labels: dict
    lo: int
    hi: int
    key: tuple | None
    weights: dict
    default: Decimal
    floor: Decimal | None
    cap: Decimal | None

    def score(self, answer):
        if not answer:
            return ZERO, None
        if self.method == "match_correct":
            return Decimal(set(answer) == set(self.key)), None
        with localcontext() as ctx:
            ctx.prec = 100
            raw = sum((self.weights.get(x, self.default) for x in answer), ZERO)
        score = raw
        if self.floor is not None:
            score = max(self.floor, score)
        if self.cap is not None:
            score = min(self.cap, score)
        return score, raw


def choice_text(node):
    """Flatten mixed content in reading order, including inline image alternatives."""
    parts = [node.text or ""]
    for child in node:
        if child.tag.rsplit("}", 1)[-1] == "img":
            parts.append(child.attrib.get("alt", "〔图片缺少替代文字〕"))
        else:
            parts.append(choice_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def read_item(data):
    if len(data) > MAX_BYTES:
        raise ItemError("XML 超过 512 KiB 限制")
    try:
        xml = data.decode("utf-8-sig")
        if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", xml, re.I) or "\0" in xml:
            raise ItemError("支持 UTF-8 单题 XML；请移除 DTD 或实体声明")
        root = ET.fromstring(xml)
    except (UnicodeError, ET.ParseError) as err:
        raise ItemError(f"UTF-8 XML 无法解析：{err}") from err
    if root.tag != tag("assessmentItem"):
        raise ItemError("需要 QTI 2.1 assessmentItem 的正式命名空间")
    if root.get("adaptive", "false") not in ("false", "0"):
        raise ItemError("不支持自适应题")
    for node in root.iter():
        local = node.tag.rsplit("}", 1)[-1]
        if local in {"templateDeclaration", "templateProcessing", "templateBlock", "templateInline", "include"} or node.get("templateIdentifier") is not None:
            raise ItemError("不支持模板化或外部引用的题目")
    proc = one(root, "responseProcessing")
    supported = {TEMPLATE + name: name for name in ("match_correct", "map_response")}
    if len(proc) or proc.get("template") not in supported or proc.get("templateLocation") is not None:
        raise ItemError("仅支持明确引用 match_correct / map_response 官方 URI 的模板")
    method = supported[proc.get("template")]
    body = one(root, "itemBody")
    interacts = [el for el in body.iter() if el.tag.rsplit("}", 1)[-1].endswith("Interaction")]
    if len(interacts) != 1 or interacts[0].tag != tag("choiceInteraction"):
        raise ItemError("需要且仅支持一个 choiceInteraction")
    interaction = interacts[0]
    decl = one(root, "responseDeclaration")
    if decl.get("identifier") != "RESPONSE" or interaction.get("responseIdentifier") != "RESPONSE":
        raise ItemError("模板和交互均须绑定 RESPONSE")
    if decl.get("baseType") != "identifier" or decl.get("cardinality") not in ("single", "multiple"):
        raise ItemError("RESPONSE 须为 identifier 类型，基数 single 或 multiple")
    if children(decl, "defaultValue"):
        raise ItemError("尚不支持带默认作答值的 RESPONSE")
    score_decl = [el for el in children(root, "outcomeDeclaration") if el.get("identifier") == "SCORE"]
    if len(score_decl) != 1 or score_decl[0].get("cardinality") != "single" or score_decl[0].get("baseType") != "float":
        raise ItemError("模板需要唯一的 single/float SCORE")
    labels = {}
    for el in children(interaction, "simpleChoice"):
        ident = el.get("identifier", "")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}", ident) or ident in labels:
            raise ItemError(f"重复或超出本工具 ASCII 范围的选项标识 {ident!r}")
        labels[ident] = " ".join(choice_text(el).split()) or "〔无可读标签〕"
    if not 1 <= len(labels) <= MAX_CHOICES:
        raise ItemError(f"选项数应在 1 至 {MAX_CHOICES} 之间")
    lo, maximum = integer(interaction, "minChoices"), integer(interaction, "maxChoices")
    if decl.get("cardinality") == "single" and maximum != 1:
        raise ItemError("single 的 maxChoices 须为 1")
    hi = min(maximum or len(labels), len(labels))
    if lo > hi:
        raise ItemError(f"没有合法作答：minChoices={lo} 超出有效上限 {hi}")
    correct = one(decl, "correctResponse", optional=True)
    key = None
    if correct is not None:
        values = [(v.text or "").strip() for v in children(correct, "value")]
        if not values or len(values) != len(set(values)) or set(values) - labels.keys():
            raise ItemError("correctResponse 包含空、重复或未知选项")
        if decl.get("cardinality") == "single" and len(values) != 1:
            raise ItemError("single 的标准答案应有一项")
        key = tuple(i for i in labels if i in values)
    if method == "match_correct" and key is None:
        raise ItemError("match_correct 缺少标准答案")
    weights, default, floor, cap = {}, ZERO, None, None
    if method == "map_response":
        mapping = one(decl, "mapping")
        default = number(mapping.get("defaultValue", "0"))
        floor = number(mapping.get("lowerBound")) if "lowerBound" in mapping.attrib else None
        cap = number(mapping.get("upperBound")) if "upperBound" in mapping.attrib else None
        if floor is not None and cap is not None and floor > cap:
            raise ItemError("映射得分下限高于上限")
        entries = children(mapping, "mapEntry")
        if not entries:
            raise ItemError("mapping 需要至少一个 mapEntry")
        for entry in entries:
            ident = entry.get("mapKey")
            if ident not in labels or ident in weights:
                raise ItemError(f"mapKey 重复或不存在 {ident!r}")
            if entry.get("caseSensitive", "true") not in ("true", "1"):
                raise ItemError("当前仅支持精确标识符映射")
            weights[ident] = number(entry.get("mappedValue"))
    return Item(root.get("title", ""), root.get("identifier", ""), method, labels, lo, hi,
                key, weights, default, floor, cap)


def audit(item, show=20):
    total = sum(comb(len(item.labels), k) for k in range(item.lo, item.hi + 1))
    if total > MAX_RESPONSES:
        raise ItemError(f"合法作答共 {total} 种，超过全量上限 {MAX_RESPONSES}；请缩小作答范围")
    key_legal = item.key is not None and item.lo <= len(item.key) <= item.hi
    key_score = item.score(item.key)[0] if key_legal else None
    counts, examples, rows, flags = Counter(), {}, [], {}
    keyed = set(item.key or ())
    for k in range(item.lo, item.hi + 1):
        for answer in combinations(item.labels, k):
            score, raw = item.score(answer)
            counts[score] += 1
            row = {"choices": list(answer), "score": format_num(score), "raw": format_num(raw)}
            examples.setdefault(score, row)
            if len(rows) < show:
                rows.append(row)
            if key_legal and score >= key_score and set(answer) != keyed:
                code = "exceeds_key" if score > key_score else "ties_key"
                flags.setdefault(code, row)
            if item.key and answer and keyed.isdisjoint(answer) and score > 0:
                flags.setdefault("distractors_positive", row)
    return {
        "item": item.identifier, "title": item.title, "template": item.method,
        "choices": item.labels, "min_choices": item.lo, "max_choices": item.hi,
        "key": list(item.key) if item.key else None, "key_legal": key_legal if item.key else None,
        "key_score": format_num(key_score), "legal_responses": total, "rows_shown": len(rows),
        "score_distribution": [{"score": format_num(s), "count": counts[s], "witness": examples[s]["choices"]}
                               for s in sorted(counts)],
        "findings": flags, "rows": rows,
    }


FINDINGS = {"exceeds_key": "与标准答案不同且得分更高", "ties_key": "与标准答案不同且同分",
            "distractors_positive": "仅选非标准选项也有正分"}


def display(answer):
    return " + ".join(answer) if answer else "∅（未作答）"


def text_report(r):
    print(f"{r['title']}  [{r['item']}]\n{r['template']}  ·  可选 {r['min_choices']}–{r['max_choices']} 项  ·  {r['legal_responses']} 种合法作答")
    print("\n选项")
    for ident, label in r["choices"].items():
        print(f"  {ident}  {label}")
    if r["key"] is None:
        print("\n题目未声明标准答案。")
    else:
        result = r["key_score"] + " 分" if r["key_legal"] else "作答数量限制使标准答案不可达"
        print(f"\n标准答案  {display(r['key'])}  →  {result}")
    print("\n得分分布（分值 / 作答数 / 示例）")
    for group in r["score_distribution"]:
        print(f"  {group['score']} / {group['count']} / {display(group['witness'])}")
    if r["findings"]:
        print("\n供编辑复核")
        for code, row in r["findings"].items():
            print(f"  {FINDINGS[code]}：{display(row['choices'])} → {row['score']} 分")
    print(f"\n作答清单  {r['rows_shown']} / {r['legal_responses']}（按选择项数、原始顺序）")
    for row in r["rows"]:
        raw = f"（映射原值 {row['raw']}）" if row["raw"] is not None else ""
        print(f"  {display(row['choices'])} → {row['score']} {raw}")


def load_item(path):
    with path.open("rb") as handle:
        return read_item(handle.read(MAX_BYTES + 1))


def compare_revisions(before, after, show):
    if before.identifier != after.identifier or set(before.labels) != set(after.labels):
        raise ItemError("修订比较需要相同题号及相同选项标识符集合")
    ids = sorted(before.labels)
    counts = Counter()
    examples = []
    sizes = sorted(set(range(before.lo, before.hi+1)) | set(range(after.lo, after.hi+1)))
    for item in (before, after):
        if sum(comb(len(ids), k) for k in range(item.lo, item.hi+1)) > MAX_RESPONSES:
            raise ItemError("修订超出全量作答上限")
    for size in sizes:
        for response in combinations(ids, size):
            old = before.score(response)[0] if before.lo <= size <= before.hi else None
            new = after.score(response)[0] if after.lo <= size <= after.hi else None
            if old == new:
                counts["unchanged"] += 1
                continue
            kind = "became_legal" if old is None else "became_illegal" if new is None else "score_changed"
            counts[kind] += 1
            if len(examples) < show:
                examples.append(dict(choices=list(response), change=kind,
                                     old=format_num(old), new=format_num(new)))
    return dict(item=after.identifier, counts=dict(counts), differences=examples)


def main():
    p = argparse.ArgumentParser(description="逐组合复核单个 QTI 2.1 选择题的计分")
    p.add_argument("xml", type=Path, help="UTF-8 单题 XML")
    p.add_argument("--show", type=int, default=20, help="展示前 N 行，默认 20；0 仅显示摘要")
    p.add_argument("--all", action="store_true", help="包含全部合法作答")
    p.add_argument("--json", action="store_true", help="导出 JSON，分值以精确十进制字符串表示")
    p.add_argument("--compare", type=Path, metavar="EARLIER_XML", help="与同一题目的较早修订逐一比较作答与分值")
    args = p.parse_args()
    if args.show < 0:
        p.error("--show 应为非负整数")
    try:
        item = load_item(args.xml)
        if args.compare:
            report = compare_revisions(load_item(args.compare), item,
                                       2*MAX_RESPONSES if args.all else args.show)
        else:
            report = audit(item, MAX_RESPONSES if args.all else args.show)
    except (OSError, ItemError) as err:
        p.exit(2, f"无法评分：{err}\n")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.compare:
        print("作答修订比较", report["item"])
        print("  ".join(f"{k}: {v}" for k, v in report["counts"].items()))
        for row in report["differences"]:
            old = row["old"] if row["old"] is not None else "不可提交"
            new = row["new"] if row["new"] is not None else "不可提交"
            print(f"  {display(row['choices'])}  {old} → {new}")
    else:
        text_report(report)


if __name__ == "__main__":
    main()
