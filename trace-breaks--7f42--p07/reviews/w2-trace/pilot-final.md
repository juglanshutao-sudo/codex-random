# P07 断迹簿 · 原批次群发 r1 独立终审

**通过，三项初审缺陷全部关闭。** 工单 `7f42-r1-pilot-final/r1`，审查人 `/root/dot_trace_audit`。修订提交 `80b590a5f593a75fabef276390e511c7922990ad`，派单所在协调提交 `e7afd2a1f1b1f1de87ee5f85de73e1c061fb29b0`。独立重算冻结目录全部 48 个项目文件的 Git blob，与修订提交逐项相符。在 Python 3.12.14、lxml 6.1.1 环境中通过 CLI 运行，生成文件均存于独立临时目录。审查未改项目源文件。

## 初审复现闭环

从同目录 [初审报告](pilot-initial.md) 逐字提取 Python 代码块，未改输入、命令或断言，在冻结项目根目录执行。初审基线的三个 FAIL 在本修订均为 PASS，脚本退出 0。另行运行 `python -B -m unittest discover -s tests -v`，11/11 通过。

| 初审缺陷 | 修订上的实际观测 |
|---|---|
| 十进制阈值被舍入并漏报 | Garmin 原件阈值 `48.999999999999999` 作为字符串完整保存，仅命中整 49 秒的 P73。48.9 同样只命中 P73，49 不命中 |
| 十进制尾数吞掉回拨及严格超限 | 任一阈值模式得到 P2 回拨 `-1E-19` 与 P3 正向 `300.0000000000000000001` 秒。P4 等于 300 秒，未列入。双阈值模式只列回拨 |
| XML 注释改变时间判读 | 在 Garmin P73 的时间中插入合法注释，完整字符串值与原件相同。仍只命中 P73 的 49 秒差，零时间警告，JSON 时间可回查 |

## 独立复验操作与结果

- **真实 Garmin 单轨。** 以 60 秒、200 米扫描 104 点原件，任一阈值命中 P32 和 P33，双阈值为空。部分审定仅切 P32 时，apply 返回 2，目标不存在。重开该计划保留 P33，导出后为 31/73 点两段；沿用原阈值重开，保留边为 `T1.S2.P2`。第二次用同一计划输出到新路径，两份结果的 SHA-256 都为 `98367be1f4fdc1b3a7eb85d6aa3abf65e6a578e89b57138fd90caaed4175ac39`。
- **连续切断。** 从同一部分计划改为切 P33，两条连续切边导出 31/1/72 点三段，沿用原策略重开为零候选。输出 SHA-256 为 `1dafb7f2d2367167125792699fcf1612cf055efb32317a7eac454fd095aecdf2`。用标准库 ElementTree 比较每次 Garmin 导出，104 个点的完整子树（坐标、高程、时间）和顺序、元数据、轨迹名、Garmin 轨迹扩展均与原件一致。
- **旧计划。** `evidence/drive-decisions.json` 和 `evidence/decisions.json` 在当前 CLI 中分别重放，结果与原归档 GPX 逐字节相同，现场多轨样本得到 3/2/1/2/1/0 点六段。旧文件 `evidence/v4/baseline-garmin.json` 的阈值为数值 49.0，得到零切输出，与 Garmin 原件逐字节相同。另将初审实际保存的两个漏报计划（长小数、XML 注释）分别与各自原输入配对，修订版重算时均提示候选集合变化，返回 2 并且没有输出。
- **新边界。** 自制四点文件跨越 Unix 纪元，含 40 位小数、+14:00 和 -08:00 时区、时间内部注释及处理指令。以 `3.01e2` 秒、500 米、双阈值扫描，P2 回拨 `-1E-40` 秒，P3 的实际时距为 `301.0000000000000000000000000000000000000001` 秒，距离和时差均超限。P4 恰为 301 秒，未命中。将秒限设成与 P3 时距相同的 40 位小数后只余 P2。保留 P2、切 P3 得 2/2 点，两次导出逐字节相同；重开仍有原 P2，注释及处理指令的内容和相邻时间文本保持一致。
- **新旧格式错误。** 分别将已完成计划的秒阈值改为 v2 数字、空字符串、负数字符串、Infinity、NaN、布尔值、带下划线字符串、null，以及 v1 字符串和 v1 布尔值。在 review 和 apply 两个入口分别执行，共 20 次均返回 2，目标均不存在。

## 额外边界的可移植输入

在项目根目录运行。用临时路径保存输入，随后执行扫描、审定、导出与重开。将 301 换成 `301.` 加上 39 个 0 和 1，即可复核相等边界。

```sh
D=$(mktemp -d)
python - "$D/source.gpx" <<'PY'
from pathlib import Path
import sys

digits = "0" * 39 + "1"
samples = [
    (0, "1970-01-01T13:59:59.<!--F-->" + digits + "+14:00"),
    (0, "1969-12-31T23:59:59Z"),
    (1, "1970-01-01T00:05:00." + digits + "<?clock utc?>Z"),
    (1, "1969-12-31T16:10:01." + digits + "-08:00"),
]
points = "".join(f'<trkpt lat="0" lon="{lon}"><time>{t}</time></trkpt>' for lon, t in samples)
Path(sys.argv[1]).write_text('<gpx xmlns="http://www.topografix.com/GPX/1/1" '
    'creator="audit" version="1.1"><trk><trkseg>' + points + '</trkseg></trk></gpx>')
PY
python -B trace_breaks.py scan "$D/source.gpx" --seconds 3.01e2 --meters 500 --match both -o "$D/scan.json"
python -B trace_breaks.py review "$D/scan.json" --keep T1.S1.P2 --cut T1.S1.P3 -o "$D/plan.json"
python -B trace_breaks.py apply "$D/source.gpx" "$D/plan.json" -o "$D/out.gpx"
python -B trace_breaks.py scan "$D/out.gpx" --seconds 301 --meters 500 --match both -o "$D/reopen.json"
```

## 余限

旧格式只能表达当时写入的数值。若旧计划把精确输入舍入成 49.0，只能按 49 秒重放。旧计划的测量与修订版有差异时，需要重新扫描并审定。距离继续采用浮点球面估算。

按原策略自动核对交付 GPX、将导出点号映射回原 cut/keep 决定，是初审列出的产品深化建议。目前仍可手动沿用阈值重扫、核对点号。此项单列保留，本次修订的三项缺陷均已独立验收关闭。
