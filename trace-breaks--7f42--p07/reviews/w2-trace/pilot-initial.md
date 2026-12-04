# P07 断迹簿 · 原批次群发 r1 独立初审

工单 `7f42-r1-pilot-audit/r1`。审查人 `/root/dot_trace_audit`。固定 main 为 `dc7b5d3aa60ad5e4c31f105674fb32fa4ceb7ad2`，项目目录 `work/trace-breaks--7f42--p07`。使用 Python 3.12.14、lxml 6.1.1，在私有临时目录通过 CLI 运行。项目源文件只读。

**结论：退回补强。** 在独立重开的 Garmin 原始记录上，逐边审定、分段、保留内容和重放均有效。另有三种合法输入会使应复核的边消失，两种发生在真实轨迹的原件或等价派生件上。原评审已修正的午夜和命名空间问题未重现，原项目测试为 7/7。

## 真实使用结果

输入为随项目发布的 gpxpy Garmin eTrex 20x 记录，SHA-256 为 `7c624f58f0675d00f780e258f0004ae7868429c8c9e577f38afda2974b507fe6`。原件含一条轨迹、一段、104 点。60 秒、200 米的任一阈值模式找到 P32（274.3761566905043 米、11 秒）和 P33（207.9096894652334 米、8 秒）。双阈值模式找到零条。

| 实际操作 | 独立打开输出后的结果 |
|---|---|
| 先切 P32，保留 P33 待定，执行 apply | 退出码 2，提示 P33 需要决策，目标不存在 |
| 重开上述计划，明确保留 P33，再导出 | 两段 31/73 点；沿用 60 秒 / 200 米重扫，原 P33 成为 T1.S2.P2，仍为 8 秒、207.9096894652334 米 |
| 对两个新路径各执行一次同一份完整计划；另行重播原仓 `evidence/drive-decisions.json` | 三次结果与随附 `evidence/drive-split.gpx` 完全相同，SHA-256 为 `98367be1f4fdc1b3a7eb85d6aa3abf65e6a578e89b57138fd90caaed4175ac39` |
| 在未决计划另开分支，连续切 P32、P33 | 31/1/72 点；沿用原策略重扫为零候选 |
| 独立使用标准库 ElementTree 逐个比较输出 | 上述输出的全部 104 个点子树（含原始坐标、高程、时间）与顺序、metadata、轨迹名、轨迹级 Garmin 扩展均与原件相同 |
| 将已导出的文件搭配原源文件的计划交给 apply | 正确拒绝源摘要不匹配，退出码 2 |

## 三个遗漏与修订标准

1. **中 · 用户输入的十进制时间界限被舍入。** 原 Garmin 第 72、73 点从 06:20:37Z 至 06:21:26Z，整 49 秒。将米数设 999999 隔离时差，秒数设为 `48.999999999999999` 后，基线计划写成 `49.0`，候选为零。对照：48.9 时只有 P73，49 时为零。CLI 及分析函数提前转换为 float，故用户指定的严格小于 49 的界限变成 49。修订应使扫描、计划存储、恢复、应用重算解释同一十进制时间界限；旧数值型计划仍须可用。
2. **中 · 有效时间戳中相同的十进制尾数会使回拨和超限丢失。** 四个同坐标点的时间依次为 2025-01-01T00:00:00.0000000000000000001Z、00:00:00Z、00:05:00.0000000000000000001Z、00:10:00.0000000000000000001Z。基线报告没有警告也没有候选。预期任一阈值模式得到 P2 回拨 `-1e-19` 秒和 P3 `300.0000000000000000001` 秒；P4 恰等于 300 秒；双阈值模式仍须列 P2。根因是十进制运算在把小数秒加到绝对纪元值时按默认 28 位有效数舍入。独立验收还应改用回拨前后的时区等价写法，并用同一份完成的精确计划重放导出。
3. **中 · XML 注释分隔时间文本后误报时间无效。** 只在原 Garmin P73 的日期与 `T` 之间插入注释，坐标与 XML 字符串值保持一致。XSD dateTime 独立检查接受该值。阈值 48.9 秒、999999 米时，原件只命中 P73，派生件漏掉 P73 并报告 `invalid-or-unzoned-time`。目前读取首段文本，遗漏注释后的文本片段。应按时间元素的完整 XML 字符串值计算并记录，保留 GPX 中原有注释。验收时也以处理指令分隔同一个值，比较计划中的时间、警告、边编号、原因，并重开导出检查标记仍在。原件与派生件应各保有自己的源字节摘要。

## 通用工作流深化

用不同于默认值的阈值工作时，仅运行 `scan published.gpx` 会以 300 秒、500 米重新判断上述真实导出，显示零个候选。这是默认策略的预期结果。保留的 P33 实际存在。原审计中的 P33 在导出后改为 S2.P2。使用者为核实某一处分段需要重新输入原策略并对照两套点编号。建议让用户拿源 GPX、已审定计划与交付 GPX，直接确认原切边已成为段界、原保留边仍连续、交付点内容与顺序正确，并给出可回查的编号。该项属于新增工作流。任一具体实现应在真实单切、连续双切、零切、调换两处分段位置且段数和点数相同的错误输出上独立验收，并重播旧计划。保持源摘要约束，使重扫新文件与重放旧决定各自有明确语义。

## 可移植复现

在固定基线的 P07 目录执行下方完整代码块。脚本仅在新临时目录落盘。它分别核对三个独立问题，在基线打印三项 `FAIL`；修订版应打印三项 `PASS`。每项打印 CLI 返回的审计数据，预期取自 XML 字符串值、独立日期推算或十进制比较。

```python
import json
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path
from lxml import etree

project = Path.cwd()
tool = project / "trace_breaks.py"
drive = project / "samples/upstream-around-visnjan-with-car.gpx"
ns = "http://www.topografix.com/GPX/1/1"
outcomes = []

with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    def scan(source, seconds, label, match="either"):
        path = work / (label + ".json")
        subprocess.run([sys.executable, "-B", str(tool), "scan", str(source),
                        "--seconds", seconds, "--meters", "999999", "--match", match,
                        "-o", str(path)], check=True, capture_output=True)
        return json.loads(path.read_bytes(), parse_float=Decimal)

    def rows(plan):
        return [(e["id"], Decimal(e["elapsed_s"]), e["reasons"]) for e in plan["candidates"]]

    def check(label, ok, evidence):
        outcomes.append(bool(ok))
        print("PASS" if ok else "FAIL", label, evidence)

    low = "48.999999999999999"
    a = scan(drive, low, "decimal")
    equal = scan(drive, "49", "equal")
    control = scan(drive, "48.9", "control")
    wanted = [("T1.S1.P73", Decimal(49), ["time-gap"])]
    check("decimal-limit", rows(a) == rows(control) == wanted and not rows(equal)
          and Decimal(str(a["policy"]["seconds"])) == Decimal(low),
          (a["policy"]["seconds"], rows(a), rows(control), rows(equal)))

    fraction = ".0000000000000000001"
    times = ["00:00:00" + fraction, "00:00:00", "00:05:00" + fraction, "00:10:00" + fraction]
    points = "".join(f'<trkpt lat="0" lon="0"><time>2025-01-01T{t}Z</time></trkpt>'
                     for t in times)
    clock = work / "precision.gpx"
    clock.write_text(f'<gpx xmlns="{ns}" creator="audit" version="1.1">'
                     f'<trk><trkseg>{points}</trkseg></trk></gpx>')
    b = scan(clock, "300", "clock")
    joint = scan(clock, "300", "joint", "both")
    want = [("T1.S1.P2", Decimal("-1e-19"), ["clock-reversed"]),
            ("T1.S1.P3", Decimal("300.0000000000000000001"), ["time-gap"])]
    check("precise-elapsed", rows(b) == want and rows(joint) == want[:1] and not b["warnings"],
          (rows(b), rows(joint), b["warnings"]))

    before = b"2020-12-18T06:21:26Z"
    after = b"2020-12-18<!-- receiver -->T06:21:26Z"
    original = drive.read_bytes()
    assert original.count(before) == 1
    marked = work / "comment.gpx"
    marked.write_bytes(original.replace(before, after))
    simple_type = etree.XMLSchema(etree.XML(b'<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">'
        b'<xs:element name="time" type="xs:dateTime"/></xs:schema>'))
    element = etree.XML(b"<time>" + after + b"</time>")
    assert simple_type.validate(element) and element.xpath("string(.)") == before.decode()
    c = scan(marked, "48.9", "comment")
    check("xml-time", rows(c) == wanted and not c["warnings"]
          and c["candidates"][0]["after"]["time"] == before.decode(), (rows(c), c["warnings"]))
sys.exit(0 if all(outcomes) else 1)
```

运行脚本时将代码保存至项目目录外，并将当前目录设为 P07 项目根。上表的真实多决定流程可用 `review --cut T1.S1.P32` 保存，再对保存文件执行 `review --keep T1.S1.P33`；双切对最初扫描执行 `review --cut T1.S1.P32 T1.S1.P33`。每个步骤均指定新的 `-o` 路径。
