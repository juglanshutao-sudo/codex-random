# Swatch Ledger · 印刷打样色卡验收

给打样员的离线命令行工具。直接导入 Fogra 的 CGATS 参考表或自备 CSV，与分光仪导出的测量表按色块 ID 对齐，指定本工单允许的最大 ΔE₀₀，即可得到要复测的具体色块。参考表中的编号可保留前导零，测量表可按扫描次序排列。支持 Python 3.9 及以上，只使用标准库。

## 实跑一次验收

在项目目录运行以下命令。首样故意含一处超差、一处漏扫和一个多余编号，程序仍会完整写出报告，退出码为 1。

```bash
python3 swatch.py examples/reference.csv examples/press-first.csv --tolerance 2 --out results/first
```

[首样逐块 CSV](evidence/v1-reports/first/patches.csv) 中，#9 实地品红的 ΔE₀₀ 为 **4.0985**，应复核墨色并复测。#5 漏扫，应补测。X09 没有参考编号，应查明来源。报告中的 ΔL\*、Δa\*、Δb\* 按「测量减参考」计算，可帮助辨认偏差方向。ΔE₀₀ 反映色差大小，不能单独确定印刷机调整量。

```bash
python3 swatch.py examples/reference.csv examples/press-retest.csv --tolerance 2 --out results/retest
python3 demo.py
python3 -m unittest discover -s tests -v
```

复样七块全数合格，最大 ΔE₀₀ 为 **0.5823**。演示脚本新建临时目录，两次调用正式命令并重新打开 CSV 和 JSON 校验；要留存制品，运行 `python3 demo.py --out results/demo`。明确指定新目录可让前一次验收继续用于追溯。[首样汇总与原值](evidence/v1-reports/first/report.json) · [复样汇总与原值](evidence/v1-reports/retest/report.json)

## 接入自己的色卡

使用 UTF-8 逗号分隔 CSV，可带 BOM，首行为区分大小写的字段名。两份文件都须含以下字段；附加业务列可保留在源文件。仪器专有格式和 Excel 工作簿可先映射为此 CSV。

|字段|含义与处理|
|---|---|
|patch_id|大小写敏感文本，去掉字段两端空白。空值、控制字符、同表重复 ID 均报错并中止。|
|L, a, b|CIELAB 原始数值，L* 在 0 至 100，三个分量均须有限，小数点使用英文句点。|
|illuminant|计算输入 Lab 时所用的光源，支持 A、C、D50、D55、D65、D75、E、F2、F7、F11。|
|observer|2 表示 CIE 1931 2°，10 表示 CIE 1964 10°。|
|geometry, backing, measurement_mode, polarization|可选测量几何、衬底、仪器测量模式与偏振状态。例如 45/0、white、M1、none。两表均声明对应列时值须相同，只在一侧声明也会报错。|

一份文件须具有一致条件，两份文件的已声明条件也须一致。软件依据仪器提供的 Lab 直接计算，每个参数因子 kL、kC、kH 都取 1。它不会从光谱计算 Lab 或进行光源转换。操作者仍须核对未录入的仪器模式、衬底、取样方式和仪器校准。演示用的容差 2 是示例工单约定。特定标准的整张样张认证还涉及规定色块、统计量和测量条件。

**报告与退出码**。无舍入的 ΔE₀₀ ≤ 容差判为 PASS。逐块状态包括 PASS、FAIL、MISSING、EXTRA。文件先按参考表次序列出，再追加测量表独有 ID。汇总均值和最大值只统计成功配对项，未配对时为 JSON null。最大值并列时列首个参考 ID。报告记录两个输入文件名、各自 SHA-256、样本数、条件、容差和参数。程序退出码 0 表示整单合格，1 表示有例外需处置，2 表示输入或输出错误。导入表格软件时把 patch_id 列设为文本。

## 从印刷参考表直接打样

```bash
python3 swatch.py examples/FOGRA39-seven.txt examples/press-first-conditions.csv --tolerance 2 --out results/cgats-first
python3 swatch.py examples/FOGRA39-seven.txt examples/press-retest-conditions.csv --tolerance 2 --out results/cgats-retest
```

两份输入均可使用受支持的表格。程序按文件首行识别 ISO28178 或 CGATS.17 单表，以 SAMPLE_ID 和 LAB_L/A/B 读取 CIELAB，检查 NUMBER_OF_FIELDS、NUMBER_OF_SETS、字段唯一性以及 END_DATA。其余 CMYK、XYZ 数值可与 Lab 共存。随附七行表从 ICC 公布的 FOGRA39 原文件抽样，仅更新色块总数并以 LF 保存。首样和复测是模拟仪器导出。[首样报告](evidence/v3-first-proof/report.json) · [复测逐块表](evidence/v3-second-proof/patches.csv)

支持 Fogra 样式的 INSTRUMENTATION 逗号分隔条件。光源与 2°/10° 观察者必须明确。支持 45/0、0/45、d/8、8/d 几何，white/black backing、no polarisation filter 和 M0–M3 模式。程序保留原说明、衬底、几何和声明的滤镜/模式；仅写 ISO 13655 时不推断 M0 或 M1。未知条件短语、重复说明、多表和不支持的表头关键字返回退出码 2。光谱表、仅 XYZ 和含其他仪器专有关键字的文件需先按前述方法转换。若测量 CSV 未标偏振状态，与声明了无偏振滤镜的 FOGRA39 比较将提示条件不一致。

**整表复验**。下载 ICC 的文件，以本机 LittleCMS 的独立 IT8 解析结果生成倒序测量表，再在容差 0 下核对 1,485 个编号及全部 4,455 个 Lab 分量。日常打样只需 Python。此项复验另需系统安装 LittleCMS 2。[原文件](https://registry.color.org/cmyk-registry/chardata/FOGRA39.txt) · [复验输出](evidence/v3-full-source.txt)

```bash
curl -fsSLo FOGRA39.txt https://registry.color.org/cmyk-registry/chardata/FOGRA39.txt
python3 -B evidence/check_fogra.py FOGRA39.txt
```

## 为什么选这些参照

|参照与已核实能力|本项目的对应能力与边界|
|---|---|
|[Sharma、Wu、Dalal](https://www.hajim.rochester.edu/ece/sites/gsharma/ciede2000/) 的 34 组公开数据覆盖中性色、蓝色区和相隔约 180° 的色相分支。|将全部数值逐对比较，也反转色对，误差须 ≤ 0.00005。作者数据是核算依据。|
|[ArgyllCMS colverify](https://www.argyllcms.com/doc/colverify.html) 可按 SAMPLE_ID 配对 CGATS/.ti3，支持 -k 计算 CIEDE2000，并列出平均和最差值。|采用 ID 配对、平均和最差值，另对缺测和多余 ID 发出工单失败信号。ArgyllCMS 的光谱、归一化与色度计校正有更宽的应用范围。|
|[Colour Science 0.4.7](https://colour.readthedocs.io/en/v0.4.7/generated/colour.difference.delta_E_CIE2000.html) 公布参数因子、示例数值及纺织参数。|复算库文档中 b* 大于 400 的示例，匹配默认值 1.6709303。CLI 固定使用一般参考参数；纺织参数组合超出本项目口径。|
|[ICC FOGRA39 登记](https://registry.color.org/cmyk-registry/fogra39) 与[公开参考表](https://registry.color.org/cmyk-registry/chardata/FOGRA39.txt)为涂布纸胶印提供预期色值。|示例从参考表抽取 ID 1、2、5、9、11、42、73 的 LAB_L/A/B，保留 D50、2°、45/0、白衬。首样/复样读数为本项目模拟，无现场测量。|

胶印参考表与分光仪核对的需求来自 ArgyllCMS 的实际打样验证流程和 ICC 对打样应用的说明。FOGRA39 的参考值来自多次测量的平滑结果。没有进行用户访谈或采集实体印样。[ArgyllCMS 验证流程](https://www.argyllcms.com/doc/refine.html) · [ICC 的 FOGRA39 用途说明](https://www.color.org/fogra39/)

## 复现与项目记录

负责人为 P07（/root/p07），登记目录为 swatch-ledger--c1d9afb7--p07。重点是跨越色相分支时的数值正确性，以及色卡行顺序变化时的可追溯性。以全部公开测试对、异常输入、首样失败和复样通过作为验收条件。开发使用 Python、unittest、公开文档检索、Superpowers 的测试驱动与完成前验证方法。

- [V0 至 V3 阶段与验收资料](evidence/stages.md)
- [V1 独立评审](../_lab/batches/20261201-c1d9afb7/reviews/p07-v1.md) · [对径高精度测试](tests/antipodes.csv) · [V3 全部测试](evidence/v3-tests.txt)
- [34 对逐项原始结果](evidence/v0-vectors.csv) · [运行记录](evidence/v1-tests.txt) · [导出重开记录](evidence/v1-workflow.txt)
- 数值核验数据来自 Sharma、Wu、Dalal 的[公开补充测试表](https://www.hajim.rochester.edu/ece/sites/gsharma/ciede2000/dataNprograms/ciede2000testdata.txt)，本地仅保留七列数值。未引入第三方实现代码。FOGRA39 七组数值的来源见上表。原创代码与原创说明采用 [MIT 许可证](LICENSE)，第三方公开数值及其归属单列于此。

[独立审查、版本与复验结果](REVIEW.md)
