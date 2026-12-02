"""单块 JCAMP-DX 红外光谱解码、接点校验与 CSV 导出。"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction

MAX_POINTS = 1_000_000
MAX_BYTES = 32 * 1024 * 1024
FIELD = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-][0-9]+)?")
TAIL = re.compile(r"[0-9]*")
PSEUDO = {}
for kind, alphabet in (("SQZ", "@ABCDEFGHI"), ("DIF", "%JKLMNOPQR")):
    PSEUDO.update({char: (kind, str(i)) for i, char in enumerate(alphabet)})
    PSEUDO.update({char.lower(): (kind, "-" + str(i)) for i, char in enumerate(alphabet) if i})
PSEUDO.update({char: ("DUP", str(i)) for i, char in enumerate("STUVWXYZs", 1)})


class Invalid(ValueError):
    def __init__(self, line, code, message):
        self.line, self.code = line, code
        super().__init__(message)


def number(raw, line):
    if len(raw) > 82 or not FIELD.fullmatch(raw):
        raise Invalid(line, "NUMBER", f"无效数值 {raw[:82]!r}")
    exp = re.search(r"[Ee]([+-][0-9]+)$", raw)
    if exp and abs(int(exp[1])) > 200:
        raise Invalid(line, "NUMBER_RANGE", "十进制指数超出 ±200")
    dec = Decimal(raw)
    if abs(dec.as_tuple().exponent) > 200:
        raise Invalid(line, "NUMBER_RANGE", "十进制指数超出 ±200")
    return Fraction(dec)


def written_unit(raw):
    return Fraction(10) ** Decimal(raw).as_tuple().exponent


def display(value):
    if value is None:
        return ""
    if value.denominator == 1:
        return str(value.numerator)
    # Terminating decimal fractions retain all digits. Repeating intervals get 32.
    divisor = value.denominator
    for prime in (2, 5):
        while divisor % prime == 0:
            divisor //= prime
    with localcontext() as ctx:
        ctx.prec = max(len(str(abs(value.numerator))) + len(str(value.denominator)) * 4, 32) if divisor == 1 else 32
        return format(Decimal(value.numerator) / Decimal(value.denominator), "f")


def tokens(line, offset, n):
    while offset < len(line):
        ch = line[offset]
        if ch in " \t,":
            offset += 1
            continue
        if ch == "?":
            yield "MISSING", None
            offset += 1
        elif ch in PSEUDO:
            kind, head = PSEUDO[ch]
            tail = TAIL.match(line, offset + 1)
            yield kind, number(head + tail[0], n)
            offset = tail.end()
        else:
            match = FIELD.match(line, offset)
            if not match:
                raise Invalid(n, "TOKEN", f"无法解读列 {offset + 1} 的字符 {ch!r}")
            if offset and line[offset-1] not in " \t," and ch not in "+-":
                raise Invalid(n, "DELIMITER", f"第 {offset + 1} 列缺少数值分隔符")
            kind = "PAC" if ch in "+-" and line[offset-1] not in " \t," else "AFFN"
            yield kind, number(match[0], n)
            offset = match.end()


def read_block(content):
    hdr, rows = {}, []
    active, finished = "", False
    for n, before in enumerate(content.splitlines(), 1):
        line = before.split("$$", 1)[0].strip()
        if not line:
            continue
        if finished:
            raise Invalid(n, "MULTIBLOCK", "END 后发现其他记录；请拆分独立单谱")
        if line.startswith("##"):
            label, eq, raw = line[2:].partition("=")
            key = re.sub(r"[-_\s]", "", label).upper()
            if not eq:
                raise Invalid(n, "LABEL", "记录缺少等号")
            if not hdr and key != "TITLE":
                raise Invalid(n, "HEADER", "首条记录应为 TITLE")
            if key in ("XYPOINTS", "PEAKTABLE", "NTUPLES", "DATATABLE", "BLOCKS"):
                raise Invalid(n, "UNSUPPORTED", f"此单谱读取器不支持 {label}")
            if key == "TITLE" and key in hdr:
                raise Invalid(n, "MULTIBLOCK", "重复 TITLE")
            if key == "END":
                finished = True
            if key in hdr and key in REQUIRED + ("DELTAX","FIRSTY","XFACTOR","YFACTOR"):
                raise Invalid(n, "DUPLICATE_HEADER", f"重复 {label}")
            hdr[key] = (raw.strip(), n)
            active = key
        elif active == "XYDATA":
            rows.append((n, line))
        elif not hdr:
            raise Invalid(n, "HEADER", "文件必须以 TITLE 开头")
        elif active in REQUIRED + ("DELTAX","FIRSTY","XFACTOR","YFACTOR") and active != "TITLE":
            raise Invalid(n, "HEADER", f"{active} 后出现额外内容")
    last = len(content.splitlines()) or 1
    if not finished:
        raise Invalid(last, "END", "缺少 ##END=")
    for key in REQUIRED:
        if key not in hdr or not hdr[key][0]:
            raise Invalid(hdr.get(key, (None,last))[1], "HEADER", f"缺少 {key}")
    return hdr, rows


REQUIRED = ("TITLE","JCAMPDX","DATATYPE","XUNITS","YUNITS","FIRSTX","LASTX","NPOINTS","XYDATA")


@dataclass
class Spectrum:
    report: dict
    samples: list
    first: Fraction
    step: Fraction
    yfactor: Fraction


def decode(content):
    hdr, rows = read_block(content)
    def raw(key):
        return hdr[key][0]
    def num(key, default=None):
        return number(*hdr[key]) if key in hdr else default

    for key, expected in (("JCAMPDX","4.24"), ("DATATYPE","INFRAREDSPECTRUM"), ("XYDATA","(X++(Y..Y))")):
        if "".join(raw(key).upper().split()) != expected:
            raise Invalid(hdr[key][1], "UNSUPPORTED", f"{key}={raw(key)}")
    count = num("NPOINTS")
    if count.denominator != 1 or not 1 <= count <= MAX_POINTS:
        raise Invalid(hdr["NPOINTS"][1], "COUNT_RANGE", f"NPOINTS 必须为 1 至 {MAX_POINTS} 的整数")
    count = int(count)
    first, last = num("FIRSTX"), num("LASTX")
    if (first == last) != (count == 1):
        raise Invalid(hdr["LASTX"][1], "AXIS", "轴端点与点数矛盾")
    step = (last-first)/(count-1) if count > 1 else Fraction(0)
    xfactor, yfactor = num("XFACTOR", Fraction(1)), num("YFACTOR", Fraction(1))
    for key, value in (("XFACTOR", xfactor), ("YFACTOR", yfactor)):
        if value == 0:
            raise Invalid(hdr[key][1], "FACTOR", f"{key} 为零")
    if "DELTAX" in hdr and count > 1:
        declared = num("DELTAX")
        if declared * step <= 0 or abs(declared-step) > written_unit(raw("DELTAX"))/2:
            raise Invalid(hdr["DELTAX"][1], "DELTAX", f"声明间隔 {declared} 与端点推算 {step} 冲突")

    samples, records = [], []
    expect_relay = False
    for line_no, line in rows:
        m = FIELD.match(line)
        if not m:
            raise Invalid(line_no, "X_FORMAT", "行首需为明码 X")
        x = number(m[0], line_no) * xfactor
        i = len(samples) - int(expect_relay)
        want_x = first + i*step
        error = abs(x-want_x)
        tolerance = written_unit(m[0])*abs(xfactor)/2
        if error > tolerance or (error and (not step or 2*error >= abs(step))):
            raise Invalid(line_no, "X_CHECK", f"样点 {i+1} 的行首 X={display(x)}，期望 {display(want_x)}")
        begin = len(samples)
        previous_kind, operand, prev_token = None, None, None
        frequencies = Counter()
        check_y = None
        for index, (kind, value) in enumerate(tokens(line,m.end(),line_no)):
            frequencies[kind] += 1
            if index == 0 and kind in ("DIF","DUP"):
                raise Invalid(line_no, "START_Y", "行首 Y 需要绝对值")
            if kind == "DUP":
                if prev_token == "DUP" or value < 2:
                    raise Invalid(line_no, "DUP_COUNT", "DUP 需要前一个操作及至少两次总计数")
                repeat = int(value)-1
            else:
                previous_kind, operand, repeat = kind, value, 1
            prev_token = kind
            if index == 0 and expect_relay:
                if operand is None or operand != samples[-1][0]:
                    raise Invalid(line_no, "Y_CHECK", f"接点原始 Y={display(operand)!r}，上一行末值 {display(samples[-1][0])}")
                check_y = display(operand)
                continue
            if len(samples) + repeat > count:
                raise Invalid(line_no, "COUNT_OVER", f"样点超出 NPOINTS={count}")
            if previous_kind == "DIF" and (not samples or samples[-1][0] is None):
                raise Invalid(line_no, "MISSING_BASE", "缺测后须先给出绝对 Y")
            for _ in range(repeat):
                y = samples[-1][0] + operand if previous_kind == "DIF" else operand
                samples.append((y,line_no))
        if not frequencies:
            raise Invalid(line_no, "EMPTY", "行首 X 后缺少 Y")
        if not begin and samples[0][0] is None:
            raise Invalid(line_no, "FIRST_Y", "首个样点缺测")
        records.append(dict(line=line_no, point=i+1, encoded_x=m[0], actual_x=display(x),
                            expected_x=display(want_x), x_error=display(error),
                            raw_y_check=check_y, added=len(samples)-begin, tokens=dict(frequencies)))
        expect_relay = previous_kind == "DIF"
    if expect_relay:
        raise Invalid(rows[-1][0], "FINAL_CHECK", "末行以 DIF 结束，缺少末点的绝对值检查行")
    if len(samples) != count:
        raise Invalid(hdr["END"][1], "COUNT_SHORT", f"实际 {len(samples)} 点，声明 {count}")
    if "FIRSTY" in hdr and abs(samples[0][0] * yfactor - num("FIRSTY")) > written_unit(raw("FIRSTY"))/2:
        raise Invalid(hdr["FIRSTY"][1], "FIRST_Y", "谱表首值与 FIRSTY 冲突")
    report = dict(title=raw("TITLE"), version=raw("JCAMPDX"), points=count, x_unit=raw("XUNITS"),
                  y_unit=raw("YUNITS"), x_factor=display(xfactor), y_factor=display(yfactor),
                  first_x=display(first), last_x=display(last), delta_x=display(step),
                  missing=sum(y is None for y,_ in samples),
                  y_checks=sum(r["raw_y_check"] is not None for r in records), records=records)
    return Spectrum(report, samples, first, step, yfactor)


def save(spectrum, out):
    # Stage the pair together. A rejected conversion cannot publish a partial CSV.
    if out.exists():
        raise FileExistsError(f"输出目录已存在，请使用新目录 {out}")
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp)/"result"
        stage.mkdir()
        report = spectrum.report
        with (stage/"spectrum.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["point", f"x [{report['x_unit']}]", f"y [{report['y_unit']}]", "raw_y", "source_line"])
            for i, (y,n) in enumerate(spectrum.samples):
                actual = None if y is None else y*spectrum.yfactor
                writer.writerow([i+1,display(spectrum.first+i*spectrum.step),display(actual),display(y),n])
        (stage/"checks.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        os.rename(stage,out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JCAMP-DX 4.24 .jdx")
    parser.add_argument("--out", type=Path, help="新目录，包含 spectrum.csv 与 checks.json；省略时只校验")
    args = parser.parse_args(argv)
    try:
        with args.input.open("rb") as f:
            data = f.read(MAX_BYTES+1)
        if len(data) > MAX_BYTES:
            raise Invalid(1, "SIZE", "文件超过 32 MiB")
        spectrum = decode(data.decode("utf-8-sig"))
        spectrum.report["input_sha256"] = hashlib.sha256(data).hexdigest()
        if args.out:
            save(spectrum,args.out)
        print(json.dumps(spectrum.report,ensure_ascii=False,indent=2))
        return 0
    except Invalid as exc:
        print(json.dumps(dict(code=exc.code,line=exc.line,message=str(exc)),ensure_ascii=False),file=sys.stderr)
        return 2
    except (OSError, UnicodeError) as exc:
        print(json.dumps(dict(code="IO",message=str(exc)),ensure_ascii=False),file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
