# Thermal Daybook · 滑翔飞行记录核对

一份跨午夜的航迹看似持续了整天，可能只是记录器写入了一条迟到的定位。Thermal Daybook 按原始行序核对 IGC 文件，给日志保管人一份能追溯到原始行号的时间与高度台账。运行时只需 Python 3.10+ 标准库，可离线使用。输出省略飞行员、设备标识和坐标。

## 使用

```sh
python3 daybook.py samples/midnight.igc
python3 daybook.py samples/midnight.igc --out my-audit
python3 daybook.py samples/midnight.igc --gap 10 --difference 75 --json
python3 -m unittest discover -s tests -v
```

将示例路径换成本地飞行记录即可。输出目录须是现有父目录下的新名字。输入错误或输出冲突返回 2。目录内有两份可交叉核对的文件。

| 文件 | 核对方法 |
|---|---|
| `audit.json` | `summary` 给出记录跨度、可覆盖的 A 定位时长和配对统计。按 `events[].line` 检查断点，按 `flagged_lines` 定位达到高度差阈值的记录。文件 SHA-256 标识原始字节。|
| `fixes.csv` | 每个可解析 B 记录一行，按 `line` 回看原文件。按 `segment` 分组绘图，折线在段落边界处断开。`order`、`validity` 分别描述时间顺序和原始定位有效性。空单元格代表无法给出相应值。|

合成样例从 2025 年 12 月 31 日跨入新年。第 7 行处于新年的第 1.5 秒，第 8 行的迟到定位被隔离。第 9 行仍有气压高度但定位为 V。第 11 行前出现 40 秒断档。11 条 B 记录中 1 条损坏，8 条可以比较高度，记录跨度 52 秒，有效定位段累计覆盖 6.5 秒。[示例导出](evidence/sample-export/)

## 解释规则

- B 核心采用固定的 35 列。检查经纬度范围、时分秒、A/V 标记和两个有符号高度字段。I 声明的 TDS 扩展支持 1–6 位小数秒，其他扩展随核心位置跳过。忽略文本头内的非 ASCII 字符。保留所有可解析的 A/V 行，损坏的 B 行按行号进入 JSON。
- 日历日期取自 HFDTE 等日期头，支持旧式紧凑写法和 `HFDTEDATE:DDMMYY,NN`。两位年用 70 分界。无有效日期时导出相对日序。日期头后的第一次定位使用明示日期。其余记录只在最后确认时刻位于 23 点且下一定位处于 00 点时推断跨日。与最后确认时刻重复或逆序时保留原始时钟并隔离。跨入次日的首小时又见 23 点时，可能是迟到的前夜记录，也可能真有约 23 小时空档，两者都需要人工核对。
- 记录跨度包含 V 定位和空档。有效段只连接相邻、递增、未超过 `--gap` 的 A 定位。V、坏行、时间隔离均打断当前段。一点段的覆盖时长为零。此数值描述采样覆盖；起飞和落地需要另外判断。
- 高度差为 GNSS 高度减气压高度，单位米。只比较通过时间核对的 A 行。GNSS 零可能表示高度掉线，全零气压序列可能来自无气压传感器的设备，两种情形保留原值并略去相应配对。这一保守策略也会略去恰好为零的真实 GNSS 高度。部分设备可能在空缺时回填或复制另一来源，单凭文件无法识别。高度基准有别，`--difference` 是检查标记阈值，不能据此直接判断传感器误差。
- 处理目标为一份记录器日志。日期头冲突、不可解释的首次晚到日期头和损坏的 I 声明报错，便于回看原件。长时间跨日中断可能缺乏定日证据。实现忽略任务、签名、校准和地图数据，并将已解析定位保存在内存中。

## 需求证据与参照

| 实际读过的来源 | 直接观察 | 对本工具的取舍 |
|---|---|---|
| [FAI Flight Recorder Technical Specification，2nd edition AL9，§2.2.3–4、Appendix A](https://www.fai.org/sites/default/files/igc_specification_dec_2024_with_al9.pdf) | GNSS 失锁时记录时间与气压高度继续。零可指 GNSS 高度掉线。压力与 GNSS 各有基准，TDS 位置由 I 记录指定。 | 将时间有效、GNSS 定位有效和高度可比性作为三个独立字段。保留 V 行原始气压高度。完整记录器合规性另有所需。 |
| [WeGlide scoring error codes](https://docs.weglide.org/contests/errors.html) | 面向用户的故障说明列出非递增时间、GNSS/气压高度异常和扩展声明问题。 | 在本地给出源行、错误类型和保守的段落边界。暂未实现其高度变化率检查、平台评分或声明审核。|
| [BGA Ladder IGC Webview](https://igcviewer.bgaladder.net/) | 本地文件选择、Barogram 页面和 Pressure/GPS 切换提供了现有的飞行后核对入口。 | 采用逐点双通道台账和断段导出，让同一行直接参与差值核对。地图、空域和航迹回放属于该参照的优势。|

这些来源证实定位时间和高度差异确实进入飞行后核对流程。日志保管人会希望私下导出带行号的台账，是据此作出的工作流推断；尚无用户访谈数据。

## 真实记录复核

公开的 WeGlide/aerofiles 单次飞行测试记录提供了与自制样例不同的输入。用第 2–7、26–30、31–35 列独立读取时间和高度，与 CLI JSON 逐项对照。仓库仅收录汇总，不收录该文件及其位置和个人属性。[固定版本原文件](https://raw.githubusercontent.com/WeGlide/aerofiles/0442a54c589f309068f68cd680b3e7d6ea0d82aa/aerofiles/analyse/test_data/94cx2191.igc) · [校验结果](evidence/recorded-check.json)

```sh
python3 experiments/check_recorded.py /path/to/94cx2191.igc
```

## 版本记录

| 阶段 | 目标与变化 | 实际检查 | 剩余问题 |
|---|---|---|---|
| V0 · clock_probe SHA b260b2ae | 单独检验跨午夜、逆序和重复定位。 | `python3 experiments/clock_probe.py` 显示朴素规则算得 86,412 秒，锚点规则为 12 秒，隔离位置 3、5。[原始输出](evidence/v0.txt) | 尚无 IGC 读取、日期或高度输出。 |
| V1 · 1.0.0 · daybook.py SHA d883b761 | 补全真实文件读取、亚秒时钟、两种高度、分段、CSV/JSON 和离线命令行。 | 10 个测试通过。逐项读取合成样例导出；1,593 条真实定位覆核得到 1 个断档、4,130 秒有效覆盖、差值中位数 +14 米。 | 未对真实 V 定位或跨午夜录制做外部平台交叉核对。 |
