# 探空气压层水汽积分

给定一次 IGRA 探空和气压上下界，命令行工具计算每个相邻气压层贡献的可降水量（mm）。分析人员可以从贡献值追到原始记录，查清干层、缺测和边界插值各自对应的气压范围。

## 运行

Python 3.9 及以上即可离线运行。将 NOAA 的 station-data.txt 解压为 ASCII 文本，先查看站号、名义 UTC 小时、层数和记录头所在行。选取时使用记录头的名义小时，原始放球钟点保留在 JSON 的 `release_hhmm` 中。

```sh
python3 column.py list data/AQM00091765_2026010100.txt
python3 column.py integrate data/AQM00091765_2026010100.txt --station AQM00091765 --utc 2026-01-01T00 --bottom 1000 --top 500
python3 column.py integrate data/missing-middle.txt --station ZZM00000001 --utc 2000-01-01T00 --bottom 990 --top 910 --format json
python3 -B -m unittest -v
```

`--bottom` 指近地端，`--top` 指高空端，单位均为 hPa。`--max-gap 100` 指两个源观测点的最大间距，默认 100 hPa。选择 50 hPa 等更严格的限值时，即使请求只截取一个宽源区间的很小部分，该区间也会成为缺口。CLI 对成功计算的三种覆盖状态都返回 0，对文件错误、记录数不符、找不到或无法唯一确定站时等错误返回 2。JSON 保留计算精度，文本表格按显示精度舍入。

## 按气压带诊断水汽与观测缺口

下面的离线命令分析同一站 5 月 5 日另一份原始探空。更换 `--break-at` 后，工具会重算任意切层边缘的混合比，分带贡献之和与请求区间的可积合计一致。切点必须互异且在上下界之间。

```sh
python3 column.py integrate data/AQM00091765_2026050500.txt --station AQM00091765 --utc 2026-05-05T00 --bottom 1000 --top 500 --break-at 850 700 --format diagnosis
```

| 气压带（hPa） | 可积厚度（hPa） | 缺测厚度（hPa） | 可积水量（mm） | 压力加权平均混合比（g/kg） |
|---|---:|---:|---:|---:|
| 1000–850 | 150.00 | 0 | 28.941 | 18.921 |
| 850–700 | 150.00 | 0 | 22.257 | 14.551 |
| 700–500 | 183.52 | 16.48 | 13.720 | 7.332 |

5 月 5 日最上方气压带较干，且观测有缺口。第 43 行（632.54 hPa）的温度和露点差同时缺报，影响 639.43 至 622.95 hPa 的两个相邻区间。已覆盖的总水量为 64.9180 mm，整柱值未知。1 月 1 日同一站的 700–500 hPa 完整覆盖，平均混合比仅 2.226 g/kg，4.540 mm 的贡献因而可直接归于观测到的干层。[5 月间断柱诊断](evidence/v3-interrupted.txt) · [1 月完整柱诊断](evidence/v3-complete.txt)

`bands` 中的平均混合比按可积厚度加权。百分比列的分母是所有可积段的水量；未覆盖带的水量、平均值和占比均置空。`support_runs` 将相邻的可积段或缺口合并，记录原账本的起讫序号、缺口原因和问题行。若需要每个厚度及出处，将 `--format diagnosis` 改为 `--format json`。

## 一次实测如何读

美属萨摩亚 AQM00091765 在 2026-01-01 00 UTC 的探空有 302 层，地面气压 1004.85 hPa。指定 1000 至 500 hPa 后，92 个观测点构成 91 段，覆盖 500.00 hPa，积分 **43.74968 mm**。其中第 4、5 行的 1000 至 925 hPa 贡献 12.78060 mm。另有 57 行缺少可定位的气压，逐行保留在全次记录中。文末给出原始档案地址。[逐层实测结果](evidence/real.json)

在合成反例中，950 hPa 的露点差被质控移除。请求 990 至 910 hPa 时，975 至 950、950 至 925 hPa 两段共缺 50 hPa。可积的 30 hPa 贡献 **3.53063 mm**，完整柱值为 `null`。两个裁剪边界在有效观测之间，以源气压对和权重标明插值来源。[反例结果](evidence/partial.json)

| 字段或状态 | 含义 |
|---|---|
| complete、partial、uncovered | 分别表示请求区间全部、部分或完全没有可积厚度 |
| supported_pw_mm | 可积区间合计，无可积区间时为 null |
| column_pw_mm | 只在完整覆盖时给出整柱积分 |
| intervals | 由底向顶排列的连续分段，包含缺口和理由 |
| source_lines、bracket_hpa | 分段所依赖的输入行、未裁剪的源气压 |
| bottom_edge、top_edge | 观测端标有行号，插值端标有高空端权重 |
| records | 整次探空的原文、输入行号、量纲转换结果和排除原因 |

## 物理约定与适用范围

读取 PRESS（第 10–15 列，Pa）、TEMP（23–27 列，0.1 °C）和 DPDP（35–39 列，0.1 °C）。令 Td = T − DPDP，采用 Bolton 液水饱和水汽压近似 e = 6.112 exp(17.67 Td / (Td + 243.5))，e 和 p 都以 hPa 计。每层干空气混合比 r = 0.622 e/(p−e)，单位 kg/kg。按气压对 r 线性插值，以 (r底 + r顶)/2 × (p底−p顶) × 100/9.80665 积分。1 kg/m² 取作 1 mm 液态水。这个混合比积分约定与 MetPy 的 PW 定义对应，若采用比湿 q = r/(1+r)，湿润剖面会得到略小的积分。

只在相邻、可用且气压间距合格的端点之间推断，两个端点之间的分布本身属于梯形近似。按气压排序，同压等混合比取最先可用的一行，同压可用值冲突时使该气压成为断点。保留缺测码 −9999、质控移除码 −8888 的区别。具有效气压的湿度缺测切断两侧积分。气压不可定位的记录保留其来源，无法在压力轴上生成断点。低于剖面或超出探空顶的范围标记为缺口。没有用相对湿度、邻次放球或气候值补齐露点差。

程序对气压使用 (0,1100] hPa、对温度使用 [−150,65] °C 作为输入合理性护栏，并排除负露点差、Td 小于 −150 °C 及 e ≥ p。液水近似在极冷环境中的外推有误差。覆盖百分比仅表示压力厚度，不能直接推断未测水量。NOAA 派生地面至 500 hPa 的产品另有完整性与湿度处理规则，本工具可指定任意合法边界。

## V0 与 V1 基线

| 轮次 | 目标与变更 | 实测结果与遗留 |
|---|---|---|
| V0 | 在原始定长行上验证单位、符号、梯形面积和源行映射 | 完整 1000–500 hPa 基线为 43.74967884 mm，首段 12.78059972 mm。原型只支持该完整切片。[原型数值](evidence/v0-output.json) |
| V1 | 引入多次放球选择、任意切层、完整覆盖分类、双向缺口定位和源行账本 | 11 个测试通过，含常混合比手算、切层可加性、重复等压冲突、质控断点、真实 CLI 与独立基线。极冷层仍按液水公式计算。[运行记录](evidence/v1-tests.txt) |

常量 r = 0.01 的解析剖面在 978–912 hPa 贡献 66 / 9.80665 = 6.7301 mm。MetPy 文档三层例使用 1000、950、900 hPa 和 20、15、10 °C 的露点。实际运行 MetPy 1.7.1 给出 11.77026 mm，此处为 11.77865 mm。上述相同的 92 个真实层用 MetPy 得 43.71329 mm，差 0.03638 mm。两组差值均低于 0.1%，方法常数和饱和水汽压公式存在差别。MetPy 独立比对可在安装了 `metpy==1.7.1` 的环境从项目根运行 `python3 evidence/reference_metpy.py`。主程序和默认测试只用标准库。[参考程序](evidence/reference_metpy.py) · [独立输出](evidence/metpy-output.json)

## V2 与 V3 核验记录

**V2 修复资料误读。** 复现独审给出的五字符 `  1_0` 后，旧 CLI 曾报告完整柱 11.5447 mm。现对 PRESS、TEMP、DPDP 和 NUMLEV 校验固定宽度与 ASCII 整数词法，坏露点差保留行号及 `depression_unreadable`，另一个有效区间保留 5.0882 mm。表头会验证实际日历、名义小时和放球钟点。名义小时 99 保留选择键 `T99`，标上小时未知；放球钟点的 HH99 标作小时精度，9999 标作未知。错误日期 `2000 32 97 77` 严格模式在第 1 行退出 2。可选 `--skip-invalid-launches` 向 stderr 打印错误，丢弃整个损坏记录块并从下一表头恢复，行号仍与原文件一致。同站同日多个 T99 导致的歧义仍会报错。[修复前](evidence/v1-regression-before.txt) · [修复后](evidence/v2-regression-after.txt) · [16 项测试](evidence/v2-tests.txt)

```sh
python3 column.py list data/recover-launches.txt --skip-invalid-launches
python3 column.py integrate data/malformed-depression.txt --station ZZM00000001 --utc 2000-01-01T00 --bottom 1000 --top 900
```

**V3 新增分带归因与连续缺口诊断。** 复核从单个相邻层推进至任意气压带的单位厚度湿度、贡献率及连续可积区间，输出清楚列示缺报行。重新处理该来源 ZIP 的 668 次探空，按 1000–500 hPa、最大间距 100 hPa 得 645 次完整、23 次部分。1 月原始每行解码与所有 91 段的数值逐项匹配 V1，5 月的 16.48 hPa 断层贯穿真实缺报湿度点。21 项离线测试含非观测点分带、缺口内部切分、全部无覆盖和标准入口验证。即使邻段均潮湿，现有观测也无法恢复缺口内真实水量。可对同一原 ZIP 运行 `python3 -B evidence/check_stations.py 原ZIP路径` 核对档案统计。[全档复算](evidence/v3-archive-check.json) · [测试记录](evidence/v3-tests.txt)

5 月样本为同一 NOAA 原档的第 70586–70891 行，SHA-256 为 `264fb35dec68ea18f163bd559aadea8730f8b86c095dfd0ee3cacb989f3f48a8`。该摘录的诊断行号从其表头重新计起。测试用损坏字段、越界日期和闰日特殊时刻均为本项目合成。

## 资料及来源

- Imke Durre, Xungang Yin, Russell S. Vose, Scott Applequist, Jeff Arnfield, Bryant Korzeniewski, and Bruce Hundermark (2016). *Integrated Global Radiosonde Archive (IGRA), Version 2*. NOAA National Centers for Environmental Information. 本项目使用 AQM00091765 站 2026 年度档的 668 次探空，随附 2026-01-01 00 UTC（第 1–303 行）及 2026-05-05 00 UTC（第 70586–70891 行）两次摘录。原始数据首次获取于 2026-12-02 UTC，引用元数据回查于 2026-12-03 UTC。[DOI 10.7289/V5X63K0Q](https://doi.org/10.7289/V5X63K0Q) · [NOAA 引用记录](https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc%3AC00975/html)
- 观测样本逐字节摘自 NOAA/NCEI IGRA v2.2 公开气象资料，档内 `AQM00091765-data.txt` 第 1–303 行，摘录 SHA-256 为 `e18acb3fd1e7088b9b4f682304d2181a2513b7ae9c9903ff047c6e0d97ee4c9f`。原 ZIP 的 SHA-256 为 `49a9824c37739bc43323ca5b9fdfef5ff6ccd27aca1bce82e5cd489852d014f9`，该年度档会更新。发布机构提供公开获取，观测来源代码为 ncdc-nws 和 ncdc-gts。[NOAA 原档](https://www.ncei.noaa.gov/pub/data/igra/data/data-y2d/AQM00091765-data-beg2026.txt.zip) · [资料集 DOI](https://doi.org/10.7289/V5X63K0Q)
- 列定义和哨兵值据 NCEI 原始格式，派生产品场景据 NCEI 产品补充说明。[格式规范](https://www.ncei.noaa.gov/pub/data/igra/data/igra2-data-format.txt) · [产品说明](https://www.ncei.noaa.gov/pub/data/igra/igra2-product-description-supplement.pdf)
- MetPy 是 UCAR/Unidata 的 BSD-3-Clause 软件。合成例复用公开例题的数值，固定列编码和反例为本项目构造。CLI、测试和参考脚本为本项目原创实现，无外部源码打包。[MetPy 例题](https://unidata.github.io/MetPy/latest/api/generated/metpy.calc.precipitable_water.html) · [MetPy 许可](https://github.com/Unidata/MetPy/blob/main/LICENSE)
- 液水经验式取自 Bolton（1980）式 10。[原文 DOI](https://doi.org/10.1175/1520-0493%281980%29108%3C1046%3ATCOEPT%3E2.0.CO%3B2)
