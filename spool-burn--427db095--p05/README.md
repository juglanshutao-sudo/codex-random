# 线盘余量簿

称一下余料，将整盘重量减去空盘皮重。把净重、线径和密度交给本地命令，检查单挤出机 Marlin 文本切片第一次超过这个重量的源行。它重放 E 坐标、退丝和重新送丝，包括打印开始前文件中的引料。

## 试用

在本目录运行。只依赖 Python 3.10+ 标准库，实测 Python 3.12.14。输入可为 UTF-8 文本，或以 .gz 结尾的 gzip 压缩文本。

```sh
python spool.py examples/bp_case.gcode.gz --diameter 2.85 --density 1.24 --available 10
```

上游 Cura 文件的 70 层走线需要 **1407.43451 mm** 新料。以其切片配置中的 2.85 mm 线径和示例材料密度 1.24 g/cm³ 折算，共 **11.133443 g**。假设秤上净余 10 g，按指令将在标为 49 的层、第 **43253 行** 超额，当行累计从 9.999790 增至 10.002441 g。密度和秤重是演示输入。改用 `--available 12` 可看余量足够的结果。[完整分层结果](evidence/bp-case.json) · [实际终端输出](evidence/bp-case.txt)

```sh
python spool.py examples/relative.gcode --diameter 1.75 --density 1.24 --available .04 --trace ledger.csv
python spool.py examples/absolute.gcode --diameter 1.75 --density 1.24 --available 1 --json
python spool.py examples/firmware-retract.gcode --diameter 1.75 --density 1.24 --available 10
python -B -m unittest -v
```

CSV 包含每次 E 运动及 G92 E，列出原行、坐标模式、位移 delta_mm、偿还 repaid_mm、未回补 debt_mm、新料 fresh_mm、累计毫米与克。正送丝先偿还未补回的回抽，超出部分才增加累计。切片器标记 `;LAYER:n` 或 `;LAYER_CHANGE` 开启新段，首个标记前的命令单列 preamble。JSON 中数值以十进制字符串提供，避免向下游传递舍入过的显示值。[短文件逐行账本](evidence/coupon-trace.csv)

退出码 **0** 表示指令估算够料，**1** 表示不足，**2** 表示输入无法可靠解释。比较用未四舍五入的内部克数，相等时可完成。缺料的文件仍会生成完整账本；解析失败保留已有 CSV。源文件从 1 开始计物理行，包括空行及注释。

## 模型与边界

质量为新料毫米数 × π × (线径毫米数 / 2)² × 密度 / 1000。采用 Python Decimal 的默认 28 位有效数字。默认起始状态是毫米、绝对 E=0、退丝欠量 0、流量 100%、单挤出机、无固件自动回抽。输入应是从此状态开始的完整任务。材料直径有误差，设备可能有打滑、手工装卸、夹具外的预送丝等影响。这里没有实机称重或打印验证。

- G0/G1 的显式 E、M82/M83、G90/G91、G92 E、G21、T0 均可解释。G90/G91 同步切回全局模式，G92 只重定义坐标，既不送丝也不清欠量。支持大小写、紧凑写法、分号注释和 UTF-8 BOM。
- 不改变本模型 E 的辅助命令可用 G4、G28、M18、M73、M84、M104–107、M109、M117、M140、M190、M201、M203–205、M220、M400。允许显式 M200 D0/S0、M209 S0、M221 S100。
- 其他流量、固件回抽、体积 E、多工具、换料/装卸、英寸、弧、宏、校验和串口格式和未知指令均停止并报行号。仅支持一行一条指令，字段用十进制数。未标层的文件仍可生成一个完整分段。

## 复核与版本

- V0 用七步轨迹区分两个模型。所有正增量之和 21 mm，回抽欠量模型及手算 14 mm。运行 `python evidence/v0_probe.py` 可再现。[预设假设与研究](DESIGN.md) · [原始结果](evidence/v0.txt)
- V1 加入指令解释、行级追溯、分层导出、独立真实文件校对和失败诊断。8 项测试包括用物理坐标历史最大值独立核算真实文件、两份等价输入、恰好够与少一小单位、拒绝不支持的指令、失败时 CSV 完整。待独立审查实际切片兼容范围。[测试原始输出](evidence/v1-tests.txt) · [拒绝样本](evidence/rejection.txt)
- 真实样本的固定版本、许可和复核方法见[第三方说明](SOURCES.md)。
