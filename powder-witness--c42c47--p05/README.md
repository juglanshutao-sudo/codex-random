# 粉晶对峰台

把一张实测峰表与多个已知候选结构放在同一条 2θ 标尺上，查出哪些反射值得复测。一个实验峰可以支持多个候选。每个候选有自己的分配单，能从图上任一根棒线追查到晶面、残差和没能解释的证据。

![方解石实验峰与三个候选的对峰图](review-demo/overlay.png)

随包案例来自 Jiménez-Vázquez 的实测方解石粉末扫描。在 ±0.15° 下，14 个实测峰中 12 个能与方解石对上，2 个与石英对上。**39.48° 同时落入两相窗口**，对应方解石 (1 1 3) 与石英同角的两个晶面族。60.80° 仍须复测。石英能解释两行，但 15 条入选石英反射中有 13 条未见对应峰，仅凭这两行无法确认样品混有石英。[逐峰对照](review-demo/peaks.csv) · [候选反射清单](review-demo/reflections.csv) · [数据与许可](SOURCES.md)

## 运行与复开

使用 Python 3.12。中文标题与相名需要系统中文字体，例如 Noto Sans CJK。绘图时会核对已安装字体能否覆盖名称中的字符。安装依赖时需要联网，此后运行和复开均可离线。在项目目录执行以下命令。每次导出选一个新目录。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python powder.py examples/review.json my-result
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

## 哪些配对取决于参数

用 `examples/review.json` 运行可同时打开 [逐峰复测清单](review-demo/sensitivity.md)。基准为 ±0.15°、零偏 0°。场景 A 只将容差放宽至 ±0.25°，场景 B 只将固定理论零偏改为 +0.12°。三个例子说明实验员可以怎样使用结果。

| 实测峰 | 实际变化 | 复核线索 |
|---|---|---|
| #2 · 26.60° | 石英峰的残差由 −0.046365° 变为 −0.166365°，场景 B 中超窗。 | 有关石英的结论对仪器校准敏感。 |
| #12 · 60.80° | 场景 A 新增方解石 (2 1 4) 和 (2 0 8)，残差分别为 +0.164614° 与 −0.165388°。一条观测只能分给前者，后者记录为 alternative。 | 两个同相晶面都在容差内，优先查看原谱局部。 |
| #13 · 64.76° | 两个场景均新增白云石 (2 0 8)，与一直可配的方解石 (3 0 0) 共享。 | 结合白云石其他应有的强线决定是否复测。 |

可在任意旧 session 上设置独立场景。例如 `python powder.py demo/session.json check-params --compare-tolerance 0.25 --compare-offset 0.12`。选取的每一项单独与同一基准相比。重新打开新 session 会复算并保留这些设置。

`sensitivity-peaks.csv` 每个场景每个观测一行。`stable` 表示兼容、分配及竞争对象在这两组指定条件下都相同。`sensitivity-pairs.csv` 列出基准或场景至少一次入窗的“观测、相、hkl”组合，附两侧理论位置、残差、分配状态、占用该模型线的观测编号和当前观测所分配的晶面。模型因角域或强度筛选缺席时，理论角和残差留空。[峰级表](review-demo/sensitivity-peaks.csv) · [逐晶面核对](review-demo/sensitivity-pairs.csv)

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
.venv/bin/python verify_revision.py
```

| 阶段 | 实际检查与结果 | 遗留问题 |
|---|---|---|
| V0 | NBS 室温硅 6 条实测线，核对独立 Bragg 公式、晶面族、前三峰强弱排序、(200) 消光及缺峰/外加线。模型与标准表最大角差 0.00053°。核验一条观测竞争两条线、及两相共用一条观测。[原始结果](evidence/v0.json) | 理想强度未拟合试样取向与仪器响应。|
| V1 | 三个 CIF 与 14 个真实拾取峰端到端；250 组匹配与穷举独立真值比较；实测窗口裁剪、非法值、哈希损坏和已有目录保护；两次导出 PNG、CSV、JSON 字节一致。亲自打开叠图后下移图注，消除横轴说明重叠。[实测记录](evidence/v1.txt) | 常规工作仍需实验员根据复测、仪器状态及缺失的强峰判断，统计数不能替代鉴相。|
| V2 | 复现独立初审的中文输入和 10 条缺字警告，修正字形覆盖后复开两次均为 0 条。亲查中英、希腊字母及纯中文导出，在图底部增加共享与未分配峰的编号。[字体实测](evidence/v2.txt) | 其他机器需有覆盖所输入文字的系统字体。|
| V3 | 真实案例逐项复算两组单变量干预，用单独导出的基准与场景峰表验证 17、16 条配对的角色、hkl、理论角、残差；另测单线换人、空匹配、非法参数及 V1 便携包复开。[实测记录](evidence/v3.txt) | 固定参数下的敏感性分析无法代替同仪器标样。|

报告版式比较过四个方向。直接用彩色叠线容易遮住强峰，同角标记的散点图丢失强度，分相独立页面要来回比对。当前采用“共标尺分轨棒图”，按方解石、石英和白云石竖排，每条轨独立归一化；共享角位用菱形标出，未分配峰用叉号标出。项目为 CLI 与静态科研图，可用 PNG 浏览器放大，无服务端、交互网页或实时采集依赖。

## 需求依据与参照

以下参照于 2026-12-02 查阅。XRDlicious 论文直接描述多个结构同时绘谱的实验工作流。逐行标明候选歧义和遗漏有助于制定复测清单，是从该工作流作出的推断；本项目没有进行访谈或统计节时。

| 参照与查阅方式 | 可检验的对应能力与差距 |
|---|---|
| [XRDlicious 原作者论文](https://journals.iucr.org/j/issues/2025/05/00/hat5006/)，阅读功能与工作流 | 比较多份候选 CIF，输出可定位的共享峰、缺峰和未配行；范围限本地候选和粉末 X 射线。|
| [pymatgen XRDCalculator 文档](https://pymatgen.org/pymatgen.analysis.diffraction.html)，阅读波长、归一化、晶面族和多结构比较接口 | 检验独立倒易晶格/结构因子结果所需的输出量；本实现使用 Gemmi，未执行跨引擎对拍。|
| [Gemmi scattering 文档](https://gemmi.readthedocs.io/en/latest/scattering.html)，阅读小分子结构因子与占位约定、实跑 0.7.3 | 处理特殊位置、等价反射及相对强度；核验室温硅的消光和强度次序。|
| [NBS 标准硅表](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nbsmonograph25-13.pdf#page=41)，实读印刷页 35 | 独立实验数值校验六个绝对峰位，支持固定波长的程序回归；现场仪器还需要同次标样。|

## V4 · 样品长标识

多个晶相批号可能没有空格。叠图现在为超过轨名宽度的标识保留轨号、前缀及后缀，生成的 `phase-key.csv` 可按轨号还原完整名称，即使两个名称首尾相同也可分辨。用同一方解石实测数据导入两种长标识，逐项匹配数仍为 12、2、0。复验脚本另覆盖首尾完全相同的第三个标识。[实测导出](evidence/long-identifiers/overlay.png) · [完整名称对照](evidence/long-identifiers/phase-key.csv)

[V4 独立复验 · 初审与终验](reviews/acceptance.md) · [本批作品目录](../_lab/batches/20261202-c42c47b00d5e/report.md)
