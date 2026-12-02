"""Audit TMX 1.4 inline codes, one translation unit at a time."""
import argparse
import csv
import json
import os
import sys
import tempfile
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path
from xml.etree import ElementTree as ET

LANG = "{http://www.w3.org/XML/1998/namespace}lang"
ANCHORS = {"bpt", "ph", "it", "hi"}
LEVELS = ["defect", "difference", "review", "accepted"]
FIELDS = ["unit", "tuid", "source_lang", "target_lang", "status",
          "findings", "source_xml", "target_xml", "source_codes", "target_codes"]


def issue(code, level, hint, **details):
    return dict(code=code, level=level, hint=hint, **details)


def number(value):
    """Identifiers are decimal numbers. Retain original spelling in the inventory."""
    if value and value.isascii() and value.isdecimal():
        return value.lstrip("0") or "0"
    return None


def walk(node, path="seg", scope="seg"):
    occurrences = Counter()
    for child in node:
        tag = child.tag
        occurrences[tag] += 1
        address = f"{path}/{tag}[{occurrences[tag]}]"
        yield child, address, scope
        yield from walk(child, address, address if tag in {"hi", "sub"} else scope)


def inspect_segment(seg, side):
    codes = []
    issues = []
    pairs = defaultdict(lambda: {"bpt": [], "ept": []})
    all_begins = defaultdict(list)
    anchored = defaultdict(list)
    types = defaultdict(list)
    uncertain = defaultdict(list)
    broken = defaultdict(list)

    def local(code, level, message, paths, **details):
        issues.append(issue(code, level, message, side=side, paths=paths, **details))

    for node, path, scope in walk(seg):
        tag = node.tag
        if tag == "sub":
            continue
        record = dict(tag=tag, path=path)
        record.update({key: node.get(key) for key in ("i", "x", "pos", "type") if key in node.attrib})
        codes.append(record)
        if tag not in ANCHORS | {"ept"}:
            local("unsupported-inline", "review", "核对供应商对该内联元素的定义。", [path])
        if tag == "it" and record.get("pos") not in ("begin", "end"):
            local("invalid-pos", "defect", "确认孤立代码的方向并填写 begin 或 end。", [path])
        if tag in {"bpt", "ept"}:
            ident = number(record.get("i"))
            if ident is None:
                local("invalid-i", "defect", "在当前语段填写成对的十进制 i 号。", [path])
            else:
                pairs[scope, ident][tag].append((len(codes), record))
                if tag == "bpt":
                    all_begins[ident].append(path)

    complete = set()
    for ident, paths in all_begins.items():
        if len(paths) > 1:
            local("duplicate-i", "defect", "为不同起点分配唯一 i，并同步对应终点。", paths, i=ident)
    for (_, ident), ends in pairs.items():
        starts, closes = ends["bpt"], ends["ept"]
        start_paths = [rec["path"] for _, rec in starts]
        end_paths = [rec["path"] for _, rec in closes]
        if not closes:
            local("unclosed-bpt", "defect", "核对原生代码，在该范围结束处补同 i 的 ept。", start_paths, i=ident)
        elif not starts:
            local("orphan-ept", "defect", "回查该终点对应的起始标记及其 i。", end_paths, i=ident)
        elif len(starts) == len(closes) == 1:
            if closes[0][0] < starts[0][0]:
                local("reversed-pair", "defect", "让结束标记位于对应起点之后。", end_paths + start_paths, i=ident)
            elif len(all_begins[ident]) == 1:
                complete.add(start_paths[0])
                starts[0][1]["mate"] = end_paths[0]
                closes[0][1]["mate"] = start_paths[0]
        if len(closes) > 1:
            local("duplicate-ept", "defect", "核对同 i 的多个终点。", end_paths, i=ident)

    seen = defaultdict(list)
    for rec in codes:
        tag, path = rec["tag"], rec["path"]
        if tag not in ANCHORS:
            continue
        kind = (tag, rec.get("pos", "") if tag == "it" else "")
        x = number(rec.get("x"))
        if x is None:
            level = "defect" if "x" in rec else "review"
            local("invalid-x" if "x" in rec else "unanchored", level,
                  "可用原始排版核对身份，或让供应商补充跨语 x 号。", [path])
            uncertain[kind].append(path)
        else:
            key = (*kind, x)
            seen[x].append(path)
            if tag == "bpt" and path not in complete:
                broken[key].append(path)
            else:
                anchored[key].append(path)
                types[key].append(rec.get("type"))
    for x, paths in seen.items():
        if len(paths) > 1:
            local("reused-x", "review", "同一 x 出现多次，请确认它是否仍能唯一定位。", paths, x=x)
    return dict(xml=ET.tostring(seg, encoding="unicode").strip(), codes=codes, issues=issues,
                anchors=anchored, types=types, unknown=uncertain, broken=broken)


def read_rules(path):
    if not path:
        return {}
    rules = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rules, list):
        raise ValueError("规则文件应为 JSON 数组。")
    result = {}
    for rule in rules:
        required = {"target", "tag", "x", "change", "max", "reason"}
        if not isinstance(rule, dict) or not required <= rule.keys() or rule.keys() - required - {"pos"}:
            raise ValueError("规则缺少必填字段或存在未知字段。")
        if any(not isinstance(rule[k], str) or not rule[k].strip() for k in required - {"max"}):
            raise ValueError("规则标识和理由应为非空字符串。")
        tag, pos = rule["tag"], rule.get("pos", "")
        if (tag not in ANCHORS or not number(rule["x"]) or rule["change"] not in ("missing", "extra")
                or type(rule["max"]) is not int or rule["max"] < 1
                or (pos not in ("begin", "end") if tag == "it" else pos != "")):
            raise ValueError("规则的标签、方向、x、变化种类或最大数量无效。")
        key = (rule["target"].casefold(), tag, pos, number(rule["x"]), rule["change"])
        if key in result:
            raise ValueError("同一范围出现重复规则。")
        result[key] = rule
    return result


def explicit_types(side, key):
    values = side["types"].get(key, [])
    if values and all(values):
        return sorted(values)
    return None


def compare(left, right, target, rules):
    results = []
    counts = [Counter({k: len(paths) for k, paths in side["anchors"].items()})
              for side in (left, right)]
    for key in sorted(counts[0].keys() | counts[1].keys()):
        diff = counts[1][key] - counts[0][key]
        tag, pos, x = key
        if not diff:
            left_types = explicit_types(left, key)
            right_types = explicit_types(right, key)
            if left_types is not None and right_types is not None and left_types != right_types:
                results.append(issue("type-change", "difference", "检查同一锚点明确声明的 type。",
                                     tag=tag, x=x, source_types=left_types, target_types=right_types,
                                     source_paths=left["anchors"][key], target_paths=right["anchors"][key]))
            continue
        missing = diff < 0
        weaker = right if missing else left
        # A known but locally broken counterpart has already been reported.
        delta = max(0, abs(diff) - len(weaker["broken"].get(key, [])))
        if not delta:
            continue
        change = "missing" if missing else "extra"
        unknown = weaker["unknown"].get((tag, pos), [])
        paths = dict(source_paths=left["anchors"].get(key, []), target_paths=right["anchors"].get(key, []))
        detail = dict(tag=tag, x=x, source_count=counts[0][key], target_count=counts[1][key], **paths)
        if pos:
            detail["pos"] = pos
        if unknown:
            results.append(issue("possible-" + change, "review", "对侧有同类无锚代码，先核对对应关系。",
                                 candidate_paths=unknown, uncertain_count=min(delta, len(unknown)), **detail))
        delta -= len(unknown)
        if delta > 0:
            rule = rules.get((target.casefold(), *key, change))
            if rule and delta <= rule["max"]:
                results.append(issue(change + "-anchor", "accepted", rule["reason"], confirmed_count=delta, **detail))
            else:
                results.append(issue(change + "-anchor", "difference",
                                     "按交付约定核对该 x 的计数，确认后修复或登记例外。", confirmed_count=delta, **detail))
    return results


def variant(variants, language, side):
    matching = variants.get(language.casefold(), [])
    if len(matching) != 1:
        return None, [issue("missing-tuv" if not matching else "duplicate-tuv", "defect",
                            "核对此翻译单元的 xml:lang 及语言变体数。", side=side, count=len(matching))]
    segs = matching[0].findall("seg")
    if len(segs) != 1:
        return None, [issue("seg-count", "defect", "为该语种确认唯一的 seg。", side=side, count=len(segs))]
    report = inspect_segment(segs[0], side)
    return report, report["issues"]


def rows(tu, index, source, targets, rules):
    variants = defaultdict(list)
    labels = {}
    blank = 0
    for tuv in tu.findall("tuv"):
        language = tuv.get(LANG, "").strip()
        if not language:
            blank += 1
        else:
            variants[language.casefold()].append(tuv)
            labels.setdefault(language.casefold(), language)
    src = labels.get(source.casefold(), source)
    choices = targets or [label for key, label in labels.items() if key != source.casefold()] or [""]
    left, source_issues = variant(variants, src, "source")
    for chosen in choices:
        dst = labels.get(chosen.casefold(), chosen)
        if dst.casefold() == src.casefold():
            raise ValueError("源语和目标语相同。")
        right, target_issues = variant(variants, dst, "target")
        findings = source_issues + target_issues
        if blank:
            findings.append(issue("missing-lang", "defect", "为缺少 xml:lang 的 tuv 确认语种。", count=blank))
        if left is not None and right is not None:
            findings += compare(left, right, dst, rules)
        levels = {f["level"] for f in findings}
        row = dict(unit=index, tuid=tu.get("tuid"), source_lang=src, target_lang=dst or None,
                   status=next((level for level in LEVELS if level in levels), "pass"), findings=findings)
        for name, segment in (("source", left), ("target", right)):
            row[name + "_xml"] = segment["xml"] if segment else None
            row[name + "_codes"] = segment["codes"] if segment else []
        yield row


def audit(stream, source=None, targets=(), rules=None):
    stack = []
    header_seen = body_seen = False
    header_source = None
    index = 0
    for event, node in ET.iterparse(stream, events=("start", "end")):
        if event == "start":
            stack.append(node)
            if len(stack) == 1 and (node.tag != "tmx" or node.get("version") not in {"1.4", "1.4b"}):
                raise ValueError("输入必须是 TMX 1.4/1.4b。")
            if len(stack) == 2 and node.tag not in {"header", "body"}:
                raise ValueError("tmx 含有未知的顶层元素。")
            if len(stack) == 2 and node.tag == "header":
                if header_seen or body_seen:
                    raise ValueError("header 位置或数量错误。")
                header_seen = True
                header_source = node.get("srclang")
                if header_source == "*all*" and not source:
                    raise ValueError("header.srclang 为 *all*，请指定 --source。")
            if len(stack) == 2 and node.tag == "body":
                if not header_seen or body_seen:
                    raise ValueError("应先有一个 header，再有一个 body。")
                body_seen = True
            continue
        if len(stack) == 3 and stack[1].tag == "body":
            if node.tag != "tu":
                raise ValueError("body 中含非 tu 子元素。")
            index += 1
            chosen_source = source or node.get("srclang") or header_source
            if not chosen_source or chosen_source == "*all*":
                raise ValueError(f"TU {index} 无明确源语，请指定 --source。")
            yield from rows(node, index, chosen_source, targets, rules or {})
            stack[1].remove(node)
        stack.pop()
    if not body_seen:
        raise ValueError("TMX 缺少 body。")


@contextmanager
def output_file(path):
    if path is None:
        yield sys.stdout
        return
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                     dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            yield out
            out.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="按翻译单元检查 TMX 1.4 内联代码")
    parser.add_argument("input", type=Path, help="本地 TMX")
    parser.add_argument("--source", help="源语，覆盖文件默认值")
    parser.add_argument("--target", action="append", default=[], help="目标语，可重复")
    parser.add_argument("--format", choices=["jsonl", "csv"], default="jsonl")
    parser.add_argument("-o", "--output", type=Path, help="输出路径，默认 stdout")
    parser.add_argument("--rules", type=Path, help="供应商约定 JSON")
    args = parser.parse_args()
    try:
        if args.output and any(p and (p.resolve() == args.output.resolve() or
               (p.exists() and args.output.exists() and p.samefile(args.output))) for p in (args.input, args.rules)):
            raise ValueError("输出路径与输入文件重合。")
        rules = read_rules(args.rules)
        targets = list(dict.fromkeys(t.casefold() for t in args.target))
        if args.source == "*all*" or any(not t.strip() or t == "*all*" for t in targets):
            raise ValueError("请选择具体语种。")
        with args.input.open("rb") as stream, output_file(args.output) as out:
            writer = None
            if args.format == "csv":
                writer = csv.DictWriter(out, fieldnames=FIELDS)
                writer.writeheader()
            for row in audit(stream, args.source, targets, rules):
                if writer:
                    writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v
                                     for k, v in row.items()})
                else:
                    print(json.dumps(row, ensure_ascii=False), file=out)
    except (ET.ParseError, OSError, ValueError, LookupError, RecursionError) as exc:
        print(f"TMX 审计失败：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
