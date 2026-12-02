#!/usr/bin/env python3
"""Source-linked editor's proof for the default MakeIndex format."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile


@dataclass
class Record:
    line: int
    levels: tuple
    encap: str
    raw_key: str
    page: str
    types: tuple = ()

    @property
    def mark(self):
        return self.encap[:1] if self.encap.startswith(("(", ")")) else ""

    @property
    def style(self):
        return self.encap[len(self.mark):]


def argument(text, pos):
    while pos < len(text) and text[pos] in " \t":
        pos += 1
    if text[pos:pos + 1] != "{":
        raise ValueError("需要用花括号括起参数")
    begin = pos + 1
    depth = 1
    pos = begin
    while pos < len(text):
        char = text[pos]
        if char in '\\"':
            pos += 2
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[begin:pos], pos + 1
        pos += 1
    raise ValueError("参数缺少右花括号")


def fields(raw):
    """Emit unquoted fields and structural characters with source offsets."""
    buf = []
    index = backslashes = 0
    while index < len(raw):
        ch = raw[index]
        if ch == '"' and backslashes % 2 == 0:
            index += 1
            if index >= len(raw):
                raise ValueError("引号后缺少字面字符")
            buf.append(raw[index])
        elif ch in "!@|":
            yield "".join(buf), ch, index
            buf = []
        else:
            buf.append(ch)
        backslashes = backslashes + 1 if ch == "\\" else 0
        index += 1
    yield "".join(buf), "", index


def parse(line, number):
    src = line.lstrip(" \t")
    if not src.startswith("\\indexentry"):
        raise ValueError("需要默认的 \\indexentry 命令")
    key, pos = argument(src, len("\\indexentry"))
    page, end = argument(src, pos)
    if src[end:].strip():
        raise ValueError("页码之后还有内容，请每行提供一个索引记录")
    levels = []
    sort = None
    encap = ""
    raw_key = key
    in_encap = False
    for field, delimiter, offset in fields(key):
        if in_encap:
            if delimiter:
                raise ValueError("封装字段内的 !、@、| 需要引号转义")
            encap = field
        elif delimiter == "@":
            if sort is not None:
                raise ValueError("同一层级有多个 @")
            sort = field
        else:
            sort_key = field if sort is None else sort
            if not sort_key:
                raise ValueError("排序键为空")
            levels.append((sort_key, (field or None) if sort is not None else None))
            sort = None
            if delimiter == "|":
                raw_key = key[:offset]
                in_encap = True
    if len(levels) > 3:
        raise ValueError("默认 MakeIndex 只支持三级索引")
    return Record(number, tuple(levels), encap, raw_key, page.strip())


def page_types(page, state):
    result = []
    for depth, part in enumerate(page.split("-")):
        if part.isascii() and part.isdigit():
            kind = "arabic"
        else:
            case = "upper" if part.isupper() else "lower"
            prefix = re.match("[ivxlcdm]+" if case == "lower" else "[IVXLCDM]+", part)
            previous = state.get(depth)
            if prefix and len(prefix[0]) > 1:
                kind = case + "-roman"
            elif prefix and previous in {case + "-roman", case + "-alpha"}:
                kind = previous
            else:
                roman = prefix and part[0].lower() in "ivx"
                kind = case + ("-roman" if roman else "-alpha")
        result.append(kind)
        state[depth] = kind
    return tuple(result)


def engine(directory, name, lines, implicit, style=None):
    path = Path(directory)
    (path / (name + ".idx")).write_text("\n".join(lines) + "\n", encoding="utf-8")
    command = ["makeindex"] + ([] if implicit else ["-r"])
    if style:
        command.extend(["-s", style])
    proc = subprocess.run(command + [name + ".idx"], cwd=path, capture_output=True)
    log_path = path / (name + ".ilg")
    log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    if proc.returncode and "0 entries accepted" not in log:
        raise ValueError("MakeIndex 运行失败 " + proc.stderr.decode(errors="replace").strip())
    output = path / (name + ".ind")
    return (output.read_text(encoding="utf-8") if output.exists() else ""), log


def transcript(log):
    results = []
    for match in re.finditer(r"(!! Input index error|## Warning) \([^\n]*?line = (\d+)[^\n]*\):\n\s+-- ([^\n]+)", log):
        severity, line, message = match.groups()
        categories = {
            "Unmatched range opening": "unclosed-range", "Unmatched range closing": "orphan-close",
            "Extra range opening": "nested-open", "multiple encaps": "same-page-styles",
            "inconsistent encapsulator": "range-style", "inconsistent page encapsulator": "range-style", "range formation": "range-type"
        }
        code = next((v for k, v in categories.items() if k.lower() in message.lower()),
                    "native-input" if severity.startswith("!!") else "native-warning")
        results.append(dict(line=int(line), code=code, message=message))
    return results


def markers(directory, source):
    # Delimiters must never coincide with text supplied by the editor.
    seed = "~" + hashlib.sha256(source.encode()).hexdigest()[:12]
    while seed in source:
        seed += "~"
    token = {k: seed + k + "~" for k in "GDNR EVX123".replace(" ", "")}
    attrs = {"preamble": "", "postamble": "", "group_skip": "", "item_0": token["G"],
             "delim_0": token["D"], "delim_n": token["N"], "delim_r": token["R"],
             "encap_prefix": token["E"], "encap_infix": token["V"],
             "encap_suffix": token["X"], "indent_space": ""}
    for level, suffixes in enumerate([["0"], ["1", "01", "x1"], ["2", "12", "x2"]]):
        for suffix in suffixes:
            attrs["item_" + suffix] = token["G"] + str(level) + token["1"]
        attrs["delim_" + str(level)] = token["D"]
    # Some builds use rRnaA without a style, but rnaRA with even an empty
    # .ist. Measure the installed executable and retain its unstyled order.
    probes = {"iv": "r", "IV": "R", "7": "n", "q": "a", "Q": "A"}
    calibration, _ = engine(directory, "calibrate",
                            [f"\\indexentry{{probe}}{{{p}}}" for p in probes], False)
    found = re.search(r"\\item probe, ([^\n]+)", calibration)
    if not found:
        raise ValueError("无法校准 MakeIndex 默认页码类别次序")
    attrs["page_precedence"] = "".join(probes[p] for p in found[1].split(", "))
    data = "".join(f'{k} "{v}"\n' for k, v in attrs.items()) + "line_max 1000\n"
    (Path(directory) / "locator.ist").write_text(data)
    return token


def framed_items(output, tok):
    """Native output may wrap between fields. Preserve literal TeX commands."""
    for part in output.replace(chr(10), "").split(tok["G"])[1:]:
        depth, rest = part.split(tok["1"], 1)
        title, delim, body = rest.partition(tok["D"])
        leaves = []
        if delim:
            style = ""
            group = None
            for data in body.split(tok["N"]):
                if data.startswith(tok["E"]):
                    style, data = data[len(tok["E"]):].split(tok["V"], 1)
                    group = len(leaves) if not data.endswith(tok["X"]) else None
                closes = data.endswith(tok["X"])
                if closes:
                    data = data[:-len(tok["X"])]
                start, _, end = data.partition(tok["R"])
                leaves.append((style, start, end or start, group))
                if closes:
                    style, group = "", None
        yield int(depth), title, leaves


def decode(output, tok):
    return {title: leaves for _, title, leaves in framed_items(output, tok)}


def native_groups(output, tok):
    """Read actual hierarchy, including parents with no locators of their own."""
    stack = []
    for depth, title, leaves in framed_items(output, tok):
        stack[depth:] = [title]
        if leaves:
            yield tuple(stack), leaves


def print_order(directory, tok, groups, source):
    """Read the original comparator's traversal, even if two printed paths match."""
    # An encapsulation boundary within a TeX argument can leave unmatched
    # braces in a key prefix. Change only the outer delimiters in this pass.
    choices = [chr(i) for i in [*range(1, 9), *range(14, 32)] if chr(i) not in source]
    if len(choices) < 2:
        raise ValueError("输入含过多控制字符，无法为排序校样选择独立定界符")
    left, right = choices[:2]
    path = Path(directory)
    style = (path / "locator.ist").read_text()
    (path / "order.ist").write_text(style + f"arg_open '{left}'\narg_close '{right}'\n")
    guide = [f"\\indexentry{left}{row.raw_key}|{gid}{right}{left}1{right}" for gid, row in groups.values()]
    output, log = engine(directory, "order", guide, False, "order.ist")
    native = list(native_groups(output, tok))
    if len(native) != len(groups) or any(len(leaves) != 1 for _, leaves in native):
        raise ValueError("排序校样未能逐一识别原始词条 " + " ".join(d["message"] for d in transcript(log)))
    return [(path, leaves[0][0]) for path, leaves in native]


def pairs(rows):
    opened = None
    ranges = []
    for rank, row in enumerate(rows):
        if row.mark == "(" and opened is None:
            opened = rank
        elif row.mark == ")" and opened is not None:
            ranges.append((opened, rank, rows[opened].line, row.line))
            opened = None
    if opened is not None:
        ranges.append((opened, len(rows) - 1, rows[opened].line, None))
    return ranges


def page_identity(row):
    """MakeIndex can print just one spelling for an equal numeric position."""
    parts = []
    for kind, label in zip(row.types, row.page.split("-")):
        if kind == "arabic":
            value = int(label)
        elif kind.endswith("-alpha"):
            value = label[:1]
        else:
            total = previous = 0
            for ch in label.lower():
                number = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100, "d": 500, "m": 1000}.get(ch, 0)
                if previous and previous < number:
                    total += number - previous
                    previous = 0
                else:
                    total += previous
                    previous = number
            value = total + previous
        parts.append((kind, value))
    return tuple(parts)


def explain(leaves, rows):
    spellings = defaultdict(list)
    positions = defaultdict(list)
    for rank, row in enumerate(rows):
        identity = page_identity(row)
        positions[identity].append(rank)
        if identity not in spellings[row.page]:
            spellings[row.page].append(identity)
    occurrences = defaultdict(int)
    spans = pairs(rows)
    results = []
    for style, first, last, style_group in leaves:
        if first not in spellings or last not in spellings:
            raise ValueError("无法将原生页码连接到输入 " + first + "--" + last)
        signature = (style, first, last)
        ordinal = occurrences[signature]
        occurrences[signature] += 1
        beginning = positions[spellings[first][min(ordinal, len(spellings[first]) - 1)]]
        ending = positions[spellings[last][min(ordinal, len(spellings[last]) - 1)]]
        low, high = beginning[0], ending[-1]
        active = [span for span in spans if span[0] <= high and span[1] >= low
                  and rows[span[0]].style == style]
        evidence = []
        for rank in range(low, high + 1):
            row = rows[rank]
            inside = any(a <= rank <= b for a, b, _, _ in active)
            if row.style == style or (inside and (row.mark or not row.style)):
                evidence.append(row.line)
        anchors = [{"open": a, "close": b} for _, _, a, b in active]
        if active:
            reason = "explicit"
            if any(a < low or b > high for a, b, _, _ in active):
                reason = "explicit-split"
            elif low < active[0][0] or high > active[-1][1]:
                reason = "explicit-extended"
        else:
            reason = "implicit" if first != last else "single"
        results.append(dict(first=first, last=last, style=style, reason=reason, lines=sorted(evidence),
                            anchors=anchors, style_group=style_group, first_lines=[rows[r].line for r in beginning if rows[r].line in evidence],
                            last_lines=[rows[r].line for r in ending if rows[r].line in evidence]))
    return results


def analyze(source, implicit=True):
    if not shutil.which("makeindex"):
        raise ValueError("需要 TeX Live 的 makeindex 可执行文件（PATH）")
    parsed, diagnostics = [], []
    original = source.splitlines()
    for line, raw in enumerate(original, 1):
        if not raw.strip():
            continue
        try:
            parsed.append(parse(raw, line))
        except ValueError as exc:
            diagnostics.append(dict(line=line, code="syntax", message=str(exc)))
    with tempfile.TemporaryDirectory(prefix="locator-galley-") as directory:
        # Blank malformed lines keep the native transcript on original source coordinates.
        accepted_lines = {r.line for r in parsed}
        tok = markers(directory, source)
        native_output, log = engine(directory, "source", [s if i in accepted_lines else "" for i, s in enumerate(original, 1)], implicit, "locator.ist")
        native_paths = native_groups(native_output, tok)
        native = transcript(log)
        diagnostics.extend(native)
        invalid = {n["line"] for n in native if n["code"] == "native-input"}
        rows = [r for r in parsed if r.line not in invalid]
        groups = {}
        ledger = []
        page_state = {}
        for row in rows:
            row.types = page_types(row.page, page_state)
            gid, _ = groups.setdefault(row.levels, (f"t{len(groups):08d}", row))
            ledger.append(f"\\indexentry{{{gid}|l{row.line:010d}}}{{{row.page}}}")
        order = print_order(directory, tok, groups, source)
        sorted_lines, _ = engine(directory, "ledger", ledger, False, "locator.ist")
        ordering = decode(sorted_lines, tok)
        native_paths = list(native_paths)
        if len(native_paths) != len(order):
            raise ValueError("原生校样与排序校样的词条数不一致")
    lookup = {r.line: r for r in rows}
    level_by_id = {gid: levels for levels, (gid, _) in groups.items()}
    entries = []
    for (path, locators), (guide_path, gid) in zip(native_paths, order):
        if guide_path != path:
            raise ValueError("排序校样与原生输出的词条路径不一致")
        levels = level_by_id[gid]
        ordered = [lookup[int(label[1:])] for label, _, _, _ in ordering[gid]]
        entries.append(dict(levels=[{"sort": s, "display": d} for s, d in levels],
                            locators=explain(locators, ordered),
                            records=[dict(line=r.line, page=r.page, types=r.types, mark=r.mark, style=r.style) for r in ordered]))
    diagnostics.sort(key=lambda d: d["line"])
    for item in diagnostics:
        item["source"] = original[item["line"] - 1] if 1 <= item["line"] <= len(original) else ""
    return dict(schema=1, engine=log.splitlines()[0], implicit=implicit,
                input_sha256=hashlib.sha256(source.encode()).hexdigest(), accepted=len(rows),
                diagnostics=diagnostics, entries=entries)


REASONS = {"single": "单页", "implicit": "连续页自动合并", "explicit": "显式范围",
           "explicit-split": "显式范围按页段拆分", "explicit-extended": "显式范围与相邻页合并"}


def proof(data):
    text = ["索引页码校样", f"隐式合并{'开启' if data['implicit'] else '关闭'} · 接受 {data['accepted']} 行 · {len(data['diagnostics'])} 条诊断", ""]
    for entry in data["entries"]:
        text.append(" › ".join(level["display"] or level["sort"] for level in entry["levels"]))
        for loc in entry["locators"]:
            label = loc["first"] if loc["first"] == loc["last"] else loc["first"] + "–" + loc["last"]
            if loc["style"]:
                label = "\\" + loc["style"] + "{" + label + "}"
            refs = ", ".join("L" + str(i) for i in loc["lines"])
            anchor = ", ".join(f"L{a['open']} → " + (f"L{a['close']}" if a["close"] else "未闭合") for a in loc["anchors"])
            if loc["style_group"] is not None:
                refs += f"  （共用封装 #{loc['style_group'] + 1}）"
            text.append(f"  {label}  {REASONS[loc['reason']]}  {refs}" + ("  [" + anchor + "]" if anchor else ""))
        text.append("")
    if data["diagnostics"]:
        text.append("需复核")
        for d in data["diagnostics"]:
            text.extend([f"  L{d['line']} [{d['code']}] {d['message']}", "    " + d["source"]])
    return "\n".join(text).rstrip() + "\n"


def main():
    p = argparse.ArgumentParser(description="从默认 .idx 输出带来源行的页码校样")
    p.add_argument("input", type=Path)
    p.add_argument("-r", "--no-implicit", action="store_true", help="关闭连续页自动合并")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    p.add_argument("-o", "--output", type=Path, help="保存校样，默认输出到终端")
    p.add_argument("--strict", action="store_true", help="完成校样后如有诊断则返回 1")
    args = p.parse_args()
    try:
        if args.output and (args.input.resolve() == args.output.resolve() or
                            (args.output.exists() and args.input.samefile(args.output))):
            raise ValueError("输出和输入指向同一文件")
        source = args.input.read_bytes().decode("utf-8")
        report = analyze(source, not args.no_implicit)
        body = json.dumps(report, ensure_ascii=False, indent=2) + "\n" if args.json else proof(report)
        if args.output:
            with tempfile.NamedTemporaryFile(mode="w", dir=args.output.parent, encoding="utf-8", delete=False) as f:
                name = f.name
                try:
                    f.write(body)
                    f.close()
                    os.replace(name, args.output)
                finally:
                    Path(name).unlink(missing_ok=True)
        else:
            print(body, end="")
        return int(args.strict and bool(report["diagnostics"]))
    except (OSError, UnicodeError, ValueError) as exc:
        print("校样失败：" + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
