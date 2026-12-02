# 变星观测空档图 · Phase Watch

把一颗已知周期的变星及其多个滤光片放在同一个相位零点，找出每个波段最久没有测到星等的相位区间，并计算该区间在指定日期之后何时出现。适合整理本地测光、编制补测顺序和附图。离线运行，仅需 Python 3.9+ 标准库。

![SDSS Stripe 82 数据的五波段折相图](evidence/stripe82/phase.svg)

## 用实测数据运行

从本目录执行以下命令。每次运行写入一个新目录，可通过修改目录名保留多个结果。

```bash
python3 phase_watch.py examples/sesar-1013184.txt \
  --target 'S82 1013184' --basis JD --epoch 2453640.791375469104 \
  --period 0.614318300907 --bands SU,SG,SR,SI,SZ --out run/stripe82
```

示例取自 Sesar 等人研究中的 SDSS Stripe 82 天琴座 RR 型变星 1013184。60 次巡天访问有 291 条有效单波段测量。所有波段采用表 2 的 g 波段极大光历元。示例保留逐波段真实曝光时刻、星等和测光误差。u 带的最大空档为 0.064440 周（约 57.0 分钟），g 带为 0.063018 周（约 55.7 分钟），两者起点分别约为 0.001491、0.082100。数据来源、参数选择、固定版本和重建方法见[数据说明](examples/SOURCES.md)。

| 文件 | 可复核内容 |
| --- | --- |
| [phase.svg](evidence/stripe82/phase.svg) | 各波段独立纵轴，数值小的亮星等朝上。两周期展示、误差棒和空档阴影。悬停数据点可见原始行号。 |
| [observations.tsv](evidence/stripe82/observations.tsv) | 每条选中观测一行。原输入行号、原始时间及类型、归一化日数、整数周期编号、相位、精确分数、观测者、星等或极限及误差。 |
| [coverage.json](evidence/stripe82/coverage.json) | 输入 SHA-256、星历、规划日期、逐带计数、并列最大空档、两端测量行号与下一次时间窗。日数、相位以十进制字符串输出。 |

## 换用自己的观测

```bash
python3 phase_watch.py examples/boundaries.txt --target DEMO \
  --basis HJD --epoch 2450000 --period 1 --bands V,B,R,I \
  --after 2450002.1 --out run/boundaries
```

- 单次读取一个本地 UTF-8（可带 BOM）AAVSO Extended 文本。要求指定 TYPE、DATE、DELIM 和每行 15 个标准字段。按目标名精确匹配、忽略大小写。省略 `--bands` 时读取所有目标波段。波段筛选中只要至少一个匹配，指定但缺测的波段也会输出。
- 支持 JD、HJD 和 EXCEL 月/日/年 12 小时制 UT 文本（可省秒、可用 a.m./p.m.）。EXCEL 对应 JD；要求星历和规划时刻使用同一基准。支持按行更新 DATE 和 OBSCODE。禁止将 JD 和 HJD 混用。EXCEL 数值序列、当地民用时、闰秒标签、BJD、光行时和时标转换超出范围。
- 支持 tab、comma、合法单字符或十进制 ASCII 分隔符。支持格式规定的无分隔符正文和注释行；只在必要科学字段进行验证。DIF 可能有不同星等零点，对选中的 DIF 记录报错。图中保留同波段不同观察者的原值；可在 TSV 用 OBSCODE 和 TRANS 检查校准差异。
- `<14.0` 是亮度上限，即目标比 14.0 等暗；用向下空三角标出。此行保留在表中和极限计数中，空档仅由实际星等测量确定。未知误差 `na` 保留，缺少误差棒。只有上限或完全缺测的波段没有可定端点的弧，报告状态为 `no_detections`。
- 命令参数使用普通十进制日数，周期必须为正。行结构、日期、数值错误有行号。失败返回码为 2，已有输出目录受保护。

## 如何读空档和时间窗

令周期为 P，历元为 E。先求 `k = floor((t−E)/P)`，再求 `φ = (t−E−kP)/P`。历元前的周期编号可为负，整数周期恰好落在相位零点。实现把十进制输入转换为有理数，精确判断端点重合和并列。每波段按唯一相位排序，以首相位加一作末点的后继。取最大相邻差，并列的弧全部输出。图中两周期和同相位的多次检测均不会增加独立相位数。

例如合成样本 V 带有三条检测，实际占据 0.25 和 0.40，最大无检测开弧自 0.40 经 1→0 到 0.25，宽 0.85 周。B 带有两个相同相位的检测，因此只有一个锚点，空弧长一周。起点和终点来自同一相位。每段时间窗保留完整 `start`、`end`，另给从指定日期起仍可用的 `available_from`。落在弧内会得到当前尚余时间；恰在弧末则前进一周期。端点已有观测，补测时选内部时刻。省略 `--after` 取所选记录最后时刻，实测演示因此重现巡天末次观测之后的历史窗口。

计算假设星历线性且适用于所求日期，报告时刻沿用输入基准。观测站位置、地平高度、日照、天气、传播到将来的星历不确定度均需观测者另外考虑。连续空弧是采样间隔，没有直接给出完整光变形状或观测成功率。

## 参照与交付边界

| 参照 | 与本工具的对应关系 |
| --- | --- |
| [AAVSO 的 VSX Supporting Documentation FAQ](https://vsx.aavso.org/vsx/index.php?view=about.faq) | 周期目标的提交需要折相图，指导资料要求星历与图上零点对应。工具用同一星历绘制两个周期，供人工检查；提交阶段所需的身份、图像和文献由观测者准备。 |
| [AAVSO Extended v1.2](https://archive.aavso.org/aavso-extended-file-format/) | 依其字段、时间、滤光片、上限和注释约定读取本地数据。通用上报系统还需检查观察者资格、星名、比较星和元数据。 |
| [Astropy TimeSeries folding](https://docs.astropy.org/en/stable/timeseries/analysis.html#folding) | 采用已知周期与历元折相的相同数学定义，固定输出 [0,1)。此工具额外保留原始行号、逐滤镜圆周最大缺口和下一次时间窗；Astropy 则提供更广的时间格式和时标处理。 |

## 验证与实现

```bash
python3 -m unittest discover -s tests -v
python3 tests/core_probe.py > /tmp/phase-circle-check.json
cmp /tmp/phase-circle-check.json evidence/v0-circle.json
```

[阶段记录](STAGES.md)包含可重放的检查。实现位于 `extended.py`（字段和时间）、`phase_math.py`（精确折相与投影）、`phase_watch.py`（审计输出和 CLI）、`chart.py`（独立矢量图）。负责人 P08。原创程序、合成边界数据和文档采用 [MIT](LICENSE)，实测数据的来源和署名见[数据说明](examples/SOURCES.md)。

### 如果每个波段还能多拍一次

给原命令增加 `--plan-one`，在结果 JSON 的各波段 `one_extra_detection` 中读取建议相位、晚于或等于规划起点的下一次日期，以及新增这次有效测量后仍然存在的最大空档。取最大弧的中点可将它等分，其他弧原样保留。因此至少要留下“最大弧的一半”和“次大弧”中较大的值。并列最大弧会各给一个选择；另一个并列缺口仍然存在。每个波段独立计算，未考虑台址可见性、曝光时长、天气或切换滤镜开销。

在 SDSS 示例里，SU 的最大空档从约 57.00 分钟降到 55.75 分钟，SG 从 55.75 分钟降到 48.42 分钟。[实测规划结果](evidence/one-visit.json)

[最终独立复验与首轮问题记录](reviews/README.md)
