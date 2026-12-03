# 谱线接点 · Ordinate Relay

本项目 V3 已通过独立复验。[审查报告与受审版本](REVIEW.md)

将单份 JCAMP-DX 4.24 红外谱转为有单位的坐标表。维护光谱档案时，可同时核对源文件指纹、每一行对应的点位，以及差分压缩的跨行检查值。可直接查看[例谱导出结果](examples/export/spectrum.csv)及[逐行报告](examples/export/checks.json)。

## 运行

在本目录使用 Python 3.10+，仅依赖标准库。开发验证环境为 Linux、CPython 3.12.14。

```sh
python3 -B ordinate_relay.py examples/difdup.jdx
python3 -B ordinate_relay.py examples/difdup.jdx --out my-spectrum
python3 -B ordinate_relay.py examples/difdup.jdx --verify examples/export
python3 -B -m unittest -v
```

第一条将完整校验报告写到标准输出。第二条还将 `spectrum.csv`、`checks.json` 一起发布到新目录；父目录须已存在。源文件保持原貌。已有输出目录会收到提示，可换用新的名称。CSV 中的样点与源行均从 1 开始。JSON 内数字字符串保留十进制精度。退出码 0 表示成功，1 表示源文件或导出目录的读写失败，2 表示源谱数据校验失败，3 表示收到的交接文件与源谱无法对应或无法读取。

## 一次资料交接

输入[压缩单谱](examples/difdup.jdx)只用了四行数据。第 16 行从原始纵坐标 −4 起，`KV` 表示连续四次加 2，行末达到 4。第 17 行从 1996 开始，乘横坐标因子 2 对应 3992 cm⁻¹，首字符 D 即上行已经生成的 4。最后的 `1989A8` 核对末点。CSV 有 12 个点，范围 4000 至 3978 cm⁻¹，纵坐标由原始值乘 0.025 得出。报告的逐行新增点数为 5、5、2、0。

当[故障例谱](examples/bad-relay.jdx)将 D 改作 E，第 17 行声称上行末值为 5。以下命令返回 `Y_CHECK`、行号和实测两值；本次不会发布输出。可对照原始仪器文件核实接点，再用确认过的版本重新导出。码字第一个值对应的原始行始终随 CSV 保存。

```sh
python3 -B ordinate_relay.py examples/bad-relay.jdx --out recovery-demo
python3 -B ordinate_relay.py examples/difdup.jdx --out recovery-demo
```

## 接收方如何复核交接包

资料维护者同时交付源 .jdx、导出目录中的 CSV 和 JSON。接收方执行以下只读命令，按自己的源文件重新解码，再重读两份交付物。成功结果列出输入 SHA-256、核对点数、记录行数与原始 Y 接点数。

```sh
python3 -B ordinate_relay.py examples/difdup.jdx --verify examples/export
```

报告核对覆盖输入摘要、源谱单位、因子、样点数、每个记录的新增样点及接点值。随后逐行读入 CSV，核对表头单位、点号、物理 X/Y、缩放前 Y 和源行号。换行与遵循 CSV 语法的引号可变化；数字需保留导出器写出的文本表示，如改变小数位数也会报告差异。报告的 JSON 空白和键顺序可变化，类型与字段必须一致。

| 接收方发现的情况 | 命令结果及处理 |
|---|---|
| 源谱的差分接点不符 | 退出 2，`Y_CHECK` 指向 .jdx 源行。先核对仪器原件。 |
| 收到的源文件与报告摘要不符 | 退出 3，`SOURCE_DIGEST`。请双方核对同一版原件。 |
| CSV 改动或报告接点值变更 | 退出 3，`CSV_VALUE` 指出 CSV 行与列，`REPORT_CONTENT` 指出 JSON 字段路径。可从已确认的原件导出到新目录。 |
| 收到旧版报告 | 缺少版本标记时默认返回 `REPORT_SCHEMA`。确认是 V1/V2 的交付物，可附加 `--legacy-receipt`。结果标明旧版号，核对源谱标定和该版已记录的全部字段。 |

复核依赖可信的源谱副本。它能检查成品与原件的一致性；文件发布者的身份、原件的真实性和仪器校准需由交接双方核实。[正常交接、CSV 篡改、源谱失效和实测谱复核记录](evidence/v3-session.json)

## 解码及边界

- 定位 `##XYDATA=(X++(Y..Y))` 与各元数据行，接收大小写等价标签、行内 `$$` 注释、常见文本说明。实际步长由 FIRSTX、LASTX、NPOINTS 推算，允许递增与递减轴。可选 DELTAX 与 FIRSTY 也会校验。
- 导出物理量需要源文件明确给出非零 XFACTOR、YFACTOR，包括恰好等于 1 的情形。缺少标定时返回 MISSING_FACTOR，指出受影响的谱表行和缺少的标签。报告 factor_sources 保存每个因子的来源行与原文。
- 每行首项为明码 X。纵坐标允许 AFFN、带符号紧排 PAC、首位压缩 SQZ、差分 DIF、重复 DUP。重复次数含首次操作，可重复绝对值或差分。上一行最终操作为差分时，下一行必须带回原始末值，结束前还需完成最后一次中继。行内绝对值可重置差分状态。
- X 行首允许半个末位书写单位的舍入；偏差达到半个采样间隔时拒收，以免相邻样点身份不明。Y 中继按缩放前分数精确比较。输出保留有限小数，循环小数显示 32 位有效数字。缺测符号 `?` 以 CSV 空值导出，占据其原始样点位置。之后要先读到绝对值才能继续做差分。
- 目标为 UTF-8/ASCII 单谱；LINK、多谱、NTUPLES、峰表与不等距 XYPOINTS 无法按此格式交换。文件限 32 MiB，点数限 100 万。该工具检查解码结构，不能验证吸收值的物理准确度、仪器标定或数据来源真实性。同一行内被改动但恰好抵消的多个差分，可能通过末值检查。

## 需求证据与参照

2004 年 12 月的 NIST/EPA 用户指南报告收录 5,228 组气相红外谱，分发形式包含合并数据以及每谱独立 JCAMP 文件。附录 A 给出 X/Y 单位、比例、端点、点数及逐行明码数据。这是为资料维护者保留坐标、单位和原始行的直接依据。[NIST SRD 35 用户指南，导言及附录 A](https://www.nist.gov/system/files/documents/srd/35_204jcmp-revised.pdf)

| 参照 | 项目采用的机制与差距 |
|---|---|
| [McDonald & Wilks，1988，§5.7–5.10、§6.2](https://iupac.org/wp-content/uploads/2021/08/JCAMP-DX_IR_1988.pdf#page=5) | 遵循缺测、原始 Y 接点、DUP 总出现次数与物理缩放。范围限于单块等距谱，未覆盖其他表形。 |
| [JCAMPDXir.jl 读取器](https://manarom.github.io/JCAMPDXir.jl/JCAMPDXir/) | 其分类型解码与 validation points 提示应保留压缩操作来源。本实现额外发布每行的绝对值中继、X 偏差和源行号；未实现 Julia 读取器较广的数据结构。 |
| [NIST 定量红外数据库](https://webbook.nist.gov/chemistry/quant-ir/index.html.en-us.en) | 真实数据把物理单位与不确定度分别记录。CSV 保留单位，资料维护者仍需原文件中的仪器和不确定度说明。 |

## 测量谱复核

[乙醇实测光谱](https://webbook.nist.gov/cgi/cbook.cgi?Index=0&JCAMP=C64175&Type=IR)按 AFFN 明码给出。用独立的逐行读取法，以各行首 X、声明的 DELTAX、两个因子重算，再重开导出的 CSV 核对 880 组 X/Y 和源行。原始资料由 NIST 分发，此处仅留[输入摘要与核对结果](evidence/nist-ethanol.json)。取得该原始 .jdx 后可自行运行：

```sh
python3 -B verify_measured.py downloaded-ethanol.jdx
```

[甲醇定量红外谱](https://webbook.nist.gov/cgi/cbook.cgi?Index=3&JCAMP=C67561&Type=IR)在第 29 行给出的间隔与 FIRSTX、LASTX、NPOINTS 所定间隔冲突。[保留的诊断](evidence/nist-methanol.json)来自原始下载文件，SHA-256 为 `75ff2441892e36eca8a7010986c3c56b7443a090934984404915b454d970a465`。该案例无法通过严格模式，须由资料提供者核对轴定义。工具从不猜测修复值。

## 开发与复现

| 阶段 | 改进、结果与仍待验证之处 |
|---|---|
| V0 | [整数中继探针](versions/v0/relay_probe.py)用手算 12 点验证多行正负差分、DUP 次数及损坏接点拒绝；[原始输出](evidence/v0.txt)。当时只接受已分解的操作，未处理真实文件。 |
| V1 | 完整 CLI、解码器、成对发布及失败恢复。四份不同编码与手算序列一致，涵盖多位 DUP、末尾差分与混合编码、缺测、两种坐标方向、舍入及导出重读；[测试输出](evidence/v1-tests.txt)。V1 于提交 `c606fd77128d7a0b509d05866a12b9c4cf91aedf` 接受独立复核。 |
| V2 | [V1 独立审查](../_lab/batches/20261202-f3af00c7/reviews/P07/root-v1.md)的 OR-01 复现了缺失因子时误标物理单位的问题。V2 强制两轴显式标定，保留书写值及源行；仅缺 X、仅缺 Y、双缺、修复后重试均已验证。[9 项测试](evidence/v2-tests.txt)及[相对 V1 的代码修改](versions/v2-calibration.patch)。 |
| V3 | 针对 OR-02，加入交接包重读、源摘要、逐字段报告比对、CSV 单元格及行数验证；支持标明版本的旧包复核。人为篡改 CSV、报告及摘要均触发诊断，NIST 乙醇 880 点的实测交接包复核成功。[13 项测试](evidence/v3-tests.txt)。[独立复验通过](REVIEW.md)。 |

源码和文档使用 [MIT 许可证](LICENSE)。五份自编示例及其输出按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。外部论文、读取器及 NIST 光谱适用各自的许可，仓库未分发其源文件。项目负责人为该批次 P07 的 Ordinate Relay 开发者。
