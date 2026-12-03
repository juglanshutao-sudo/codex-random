# Gran 滴定簿

> V3 已通过独立终验。[评审与版本](../_lab/batches/20261202-f76466f912/reviews/P06/README.md) · [批次运行记录](../_lab/batches/20261202-f76466f912/clean-run/README.md) · [同批作品与启动命令](../_lab/batches/20261202-f76466f912/README.md)

把现场滴定表中的累计加酸量和 pH 转成酸端 Gran 图的端点、碱度或酸中和容量（ANC）。适合手头有原始曲线、需要解释“换几行数据，端点会移动多少”的水质分析员。

## 复算 Hansen Cave 水样

Python 3.10+，只用标准库。在本目录执行，输出目录需尚未存在。

```sh
python3 -B gran.py examples/hansen.json examples/hansen.csv --out result-hansen
python3 -B gran.py examples/hansen.json examples/hansen.csv --rows 22:27 --reason "排除靠近端点的两个读数" --out result-alt
python3 -B -m unittest -v
```

首条命令选中 CSV 第 20–27 行，得 198.247 counts（0.247808 mL），4.00458 meq/L，200.4 mg/L as CaCO₃。打开 points.csv 查读数、参与标记和残差，windows.csv 按行号查近邻拟合，再看 report.txt 和 result.json 中的元数据、方法、选窗理由与原 CSV 指纹。完整示例产物见 [evidence/hansen-v3](evidence/hansen-v3/report.txt)。

## 自己的水样

复制 examples/hansen.json。sample_type 填 filtered 或 whole，对应 alkalinity 或 ANC。sample_ml 是取样初始体积 mL，acid_eq_per_l 是当量浓度，acid_factor 是乘在酸浓度上的有效校正，无校正填 1。仪器给出滴定酸的摩尔浓度时，先按酸的当量换算。若浓度已作校正，校正因子填 1。

CSV 第一行使用 acid_ml,pH、acid_ul,pH 或 acid_counts,pH。输入累计体积，升序。使用 counts 时另填本仪器的 counts_per_ml。已按仪器标定换算至 mL 的读数应使用 acid_ml。所有 pH 应在 0–14 这一操作范围。出现错行、重复体积或元数据缺漏时先核对工作纸，程序会指出问题并以状态 2 退出。

## 如何读拟合

对每个酸后点，y = (样品 mL + 累计酸 mL) × 10⁻ᵖᴴ。对 y 和累计体积 x 做带自由截距的最小二乘回归，横轴截距 B = −b/m。结果 meq/L = 1000 × B × 当量浓度 × 校正 / 样量，再乘 50.0435 得 mg/L as CaCO₃。数字计数先除以仪器倍率转成 mL。假设酸过量区内活度因素变化小，酸后斜率应为正，B 应小于首个拟合体积。原水已呈酸性时可能出现负值。

默认从末行回溯，取连续 pH ≤ 3.8 的尾段。可用 --ph-max 调整（≤ 4.2），或用 --rows 在该上限内指定原 CSV 的闭区间，至少四点。自动比较左右边界各移动至多两行的全部组合，保留至少四点，上界超过 4.2 的候选在表中标明。候选可能越过所选 pH 上限，以便显露选窗敏感度。R² 只描述已选点线性程度，结合残差、酸端覆盖与原始记录决定是否采信。窗口范围描述取点的影响，整套测量另有误差。本程序只计算酸端 F1。

## 数据、比对和阶段

Hansen Cave 2012-06-27 的 26 对累计计数与 pH 手录自附录 C。过滤样 100 mL，酸 1.60 eq/L，校正 1.010，仪器 800 counts/mL。论文用拐点法报告 203.0 counts、4.10 meq/L、205.2 mg/L。代入该端点得 4.1006 meq/L、约 205.2 mg/L，独立核对了单位链。本工具默认窗口与其相差约 −4.75 counts，这是两种端点估计的实样差异。[原始实验及报告](https://www.academia.edu/66118226/Investigating_vadose_zone_hydrology_in_alpine_karst_aquifers_using_quantitative_groundwater_tracing_methods_Timpanogos_Cave_National_Monument_Utah_County_Utah)

V0 命令 `python3 -B evidence/v0.py`。无选窗约束的试算表明将 pH 上限放宽到 5.5 会混入端点另一侧，结果低至 3.88424 meq/L。原始终端输出在 evidence/v0.txt。V1 增加格式检查、连续尾段/人工记录、敏感度和残差工作表，命令和示例见上方。V1 原始报告与测试保存在 evidence/hansen-v1/ 和 evidence/v1-tests.txt。立项目标、三个参照与范围见 AGREEMENT.md。

## 归档和逐点复核

每次运行将此次读取的两份原始输入按字节保存到输出目录 source/。result.json 的 sources 同时记录原文件名、归档相对路径和 SHA-256。可从归档重跑同样的 --ph-max、--rows、--reason。JSON 每一层对象均要求键唯一，以免相同字段的不同录入被覆盖。完整原始输入也会随归档交接。

points.csv 对每个选中点列出 omit_endpoint_ml、omit_delta_ml 和 omit_delta_meq_l。每次仅剔除当前一行，剩余点保持原样和原顺序；有符号变化量为重算值减所选全窗值。若剩余点不足四个或拟合失效，omit_issue 解释原因，数值留空。未入选行的四个影响字段全为空。逐点重算共做 n 次拟合，计算量随入选点数平方增长；适用于现场工作表。

Hansen Cave 的最强单点为 CSV 第 20 行（208 counts，pH 3.63）。去掉它，端点从 198.2466 变为 197.5828 counts，碱度下降 0.0134092 meq/L。更换邻近窗口的全范围跨度为 0.07420 meq/L。前者用于定位需检查的读数，后者衡量区间选择；两者都不能代替重复实验和电极校准。第 20 行仍保留在默认拟合。

## 修订记录和复现

| 阶段 | 检查、处理及结果 | 证据 |
|---|---|---|
| V2 | 独立评审构造浓度字段 1.60 和 0.160 重名，V1 实际返回 0.40046 meq/L。改为解析时拒绝重复键，包含嵌套对象；同样的输入退出 2，且无输出目录。绑定原 JSON 与 CSV 的字节及指纹，验证了带 BOM 的输入。 | [独立评审](../_lab/batches/20261202-f76466f912/reviews/P06/field/review.md) · [复验输出](evidence/v2-check.txt) · [6 项测试](evidence/v2-tests.txt) |
| V3 | 为原选窗所有行加留一影响值，保留原始拟合，增加四点窗口无法继续拆减的诊断。实样的 8 个留一端点以 40 位有效数字的十进制运算、独立成对差乘积公式核对到 1e-12 mL 内。 | [8 行复算](evidence/v3-independent.txt) · [7 项测试](evidence/v3-tests.txt) · [最终工作表](evidence/hansen-v3/points.csv) |

```sh
python3 -B -m unittest -v
python3 -B evidence/check_omissions.py
```

Python 标准库处理 CSV/JSON、最小二乘与归档，Decimal 用于独立计算测试，未引入外部程序包。默认端点和数量单位已经实样与解析例核对；实地采样、方法学认证和水中物种估计均超出本项目范围。V3 等待独立复验。
