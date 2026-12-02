# 粉晶对峰台

把一张实测峰表与多个已知候选结构放在同一条 2θ 标尺上，查出哪些反射值得复测。一个实验峰可以支持多个候选。每个候选有自己的分配单，能从图上任一根棒线追查到晶面、残差和没能解释的证据。

![方解石实验峰与三个候选的对峰图](demo/overlay.png)

随包案例来自 Jiménez-Vázquez 的实测方解石粉末扫描。在 ±0.15° 下，14 个实测峰中 12 个能与方解石对上，2 个与石英对上。**39.48° 同时落入两相窗口**，对应方解石 (1 1 3) 与石英同角的两个晶面族。60.80° 仍须复测。石英能解释两行，但 15 条入选石英反射中有 13 条未见对应峰，仅凭这两行无法确认样品混有石英。[逐峰对照](demo/peaks.csv) · [候选反射清单](demo/reflections.csv) · [数据与许可](SOURCES.md)

## 运行与复开

使用 Python 3.12。安装依赖时需要联网，此后运行和复开均可离线。在项目目录执行以下命令。每次导出选一个新目录。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python powder.py examples/calcite.json my-result
.venv/bin/python powder.py my-result/session.json replay-result
.venv/bin/python powder.py my-result/session.json wider-result --tolerance 0.25
```

打开 `my-result/overlay.png` 查看叠图，或用电子表格打开以下文件。CSV 使用 UTF-8。整份结果目录可搬到另一台已安装依赖的机器复算。

| 文件 | 如何使用 |
|---|---|
| peaks.csv | 先按 observed_id 定位实测峰。relation=assigned 是该相一对一分配，alternative 表示落在窗口内但被其他配对占用，none 表示没有候选线。残差取实测减含零偏的理论角。|
| reflections.csv | 按相筛选 status=missing 可查理论出现、实测未分配的线。共角但不等价的晶面族用斜线分列，multiplicity 给出各族多重性。|
| summary.json、outside.csv | 汇总每相的匹配、缺峰与 RMS 角偏差，另列窗口以外的原始峰。|
| session.json、inputs/ | 包含运行参数、来源、实际使用的 CSV/CIF 副本及 SHA-256。重跑会校验副本。|

## 输入约定

复制 `examples/calcite.json`，替换 `peaks` 和 `candidates`。各路径相对于 JSON 所在目录。每个 CIF 需含一个数据块、有效晶胞、能解析到标准设置的空间群以及带元素的分数坐标。占位缺省为 1。例子的 CSV 列名为 `two_theta,intensity`，单位分别是度和非负实测强度。程序排序后编号，输出保存原强度。输入是已经拾取的峰，每一行代表一条观测。

| 参数 | 含义 |
|---|---|
| wavelength | 入射波长，Å。案例以 1.540598 Å 近似原作者所述的 Cu Kα，未拟合 Kα 双线。|
| range | 观测角窗口，度。只有窗内可见、通过强度门槛的模型线参与分配。|
| tolerance | 实测与模型的最大绝对角差，度。|
| offset | 加到每一条理论 2θ 的固定仪器零偏，度。优先使用同次测量、独立标样的校准值。|
| min_relative | 各候选在所选窗内最强棒线归一至 100 后的强度门槛，百分数。|

命令行可覆写 `--wavelength`、`--range LOW HIGH`、`--tolerance`、`--offset`、`--min-relative`。样品未提供同仪器标样；演示使用零偏 0，硅表只用来校验程序。实测案例在 ±0.05° 下方解石匹配数为 0；到 ±0.25° 有 13 对，白云石此时亦偶合 1 对。放宽窗宽或调整偏移前，应检查残差是否朝同一方向偏移。[实测敏感性结果](evidence/v1.txt)

## 方法与边界

Gemmi 0.7.3 从晶胞计算倒易晶格并处理空间群消光，将特殊位置占位换算为结构因子所用的占位。使用 X 射线原子散射因子和 CIF 提供的位移参数，按晶面族多重性和无偏振 Bragg–Brentano 几何的 Lorentz–polarization 因子累加强度。同角差低于 0.00001° 的族合并保留各自 hkl。近邻峰超出该阈值时继续独立参与竞争。

对每个候选，把容差内的“实测峰、理论峰”配对画成有序边。求严格递增的最长配对序列，同匹配数优先最小总绝对残差。每相中的实测与理论各只能使用一次。图上颜色说明位置兼容相数；峰表中的 relation 另行记录是否获分配。实测强度用来阅读与复核，未用于配对目标。模型采用理想粉末条件，不拟合谱线轮廓、择优取向、微应变、相含量或样品位移。

## 验证与设计迭代

```sh
.venv/bin/python v0.py
.venv/bin/python verify.py
```

| 阶段 | 实际检查与结果 | 遗留问题 |
|---|---|---|
| V0 | NBS 室温硅 6 条实测线，核对独立 Bragg 公式、晶面族、前三峰强弱排序、(200) 消光及缺峰/外加线。模型与标准表最大角差 0.00053°。核验一条观测竞争两条线、及两相共用一条观测。[原始结果](evidence/v0.json) | 理想强度未拟合试样取向与仪器响应。|
| V1 | 三个 CIF 与 14 个真实拾取峰端到端；250 组匹配与穷举独立真值比较；实测窗口裁剪、非法值、哈希损坏和已有目录保护；两次导出 PNG、CSV、JSON 字节一致。亲自打开叠图后下移图注，消除横轴说明重叠。[实测记录](evidence/v1.txt) | 常规工作仍需实验员根据复测、仪器状态及缺失的强峰判断，统计数不能替代鉴相。|

报告版式比较过四个方向。直接用彩色叠线容易遮住强峰，同角标记的散点图丢失强度，分相独立页面要来回比对。当前采用“共标尺分轨棒图”，按方解石、石英和白云石竖排，每条轨独立归一化；共享角位用菱形标出，未分配峰用叉号标出。项目为 CLI 与静态科研图，可用 PNG 浏览器放大，无服务端、交互网页或实时采集依赖。

## 需求依据与参照

以下参照于 2026-12-02 查阅。XRDlicious 论文直接描述多个结构同时绘谱的实验工作流。逐行标明候选歧义和遗漏有助于制定复测清单，是从该工作流作出的推断；本项目没有进行访谈或统计节时。

| 参照与查阅方式 | 可检验的对应能力与差距 |
|---|---|
| [XRDlicious 原作者论文](https://journals.iucr.org/j/issues/2025/05/00/hat5006/)，阅读功能与工作流 | 比较多份候选 CIF，输出可定位的共享峰、缺峰和未配行；范围限本地候选和粉末 X 射线。|
| [pymatgen XRDCalculator 文档](https://pymatgen.org/pymatgen.analysis.diffraction.html)，阅读波长、归一化、晶面族和多结构比较接口 | 检验独立倒易晶格/结构因子结果所需的输出量；本实现使用 Gemmi，未执行跨引擎对拍。|
| [Gemmi scattering 文档](https://gemmi.readthedocs.io/en/latest/scattering.html)，阅读小分子结构因子与占位约定、实跑 0.7.3 | 处理特殊位置、等价反射及相对强度；核验室温硅的消光和强度次序。|
| [NBS 标准硅表](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nbsmonograph25-13.pdf#page=41)，实读印刷页 35 | 独立实验数值校验六个绝对峰位，支持固定波长的程序回归；现场仪器还需要同次标样。|
