# Gran 滴定簿

把现场滴定表中的累计加酸量和 pH 转成酸端 Gran 图的端点、碱度或酸中和容量（ANC）。适合手头有原始曲线、需要解释“换几行数据，端点会移动多少”的水质分析员。

## 复算 Hansen Cave 水样

Python 3.10+，只用标准库。在本目录执行，输出目录需尚未存在。

```sh
python3 -B gran.py examples/hansen.json examples/hansen.csv --out result-hansen
python3 -B gran.py examples/hansen.json examples/hansen.csv --rows 22:27 --reason "排除靠近端点的两个读数" --out result-alt
python3 -B -m unittest -v
```

首条命令选中 CSV 第 20–27 行，得 198.247 counts（0.247808 mL），4.00458 meq/L，200.4 mg/L as CaCO₃。打开 points.csv 查读数、参与标记和残差，windows.csv 按行号查近邻拟合，再看 report.txt 和 result.json 中的元数据、方法、选窗理由与原 CSV 指纹。完整示例产物见 evidence/hansen-v1/。

## 自己的水样

复制 examples/hansen.json。sample_type 填 filtered 或 whole，对应 alkalinity 或 ANC。sample_ml 是取样初始体积 mL，acid_eq_per_l 是当量浓度，acid_factor 是乘在酸浓度上的有效校正，无校正填 1。仪器给出滴定酸的摩尔浓度时，先按酸的当量换算。若浓度已作校正，校正因子填 1。

CSV 第一行使用 acid_ml,pH、acid_ul,pH 或 acid_counts,pH。输入累计体积，升序。使用 counts 时另填本仪器的 counts_per_ml。已按仪器标定换算至 mL 的读数应使用 acid_ml。所有 pH 应在 0–14 这一操作范围。出现错行、重复体积或元数据缺漏时先核对工作纸，程序会指出问题并以状态 2 退出。

## 如何读拟合

对每个酸后点，y = (样品 mL + 累计酸 mL) × 10⁻ᵖᴴ。对 y 和累计体积 x 做带自由截距的最小二乘回归，横轴截距 B = −b/m。结果 meq/L = 1000 × B × 当量浓度 × 校正 / 样量，再乘 50.0435 得 mg/L as CaCO₃。数字计数先除以仪器倍率转成 mL。假设酸过量区内活度因素变化小，酸后斜率应为正，B 应小于首个拟合体积。原水已呈酸性时可能出现负值。

默认从末行回溯，取连续 pH ≤ 3.8 的尾段。可用 --ph-max 调整（≤ 4.2），或用 --rows 在该上限内指定原 CSV 的闭区间，至少四点。自动比较左右边界各移动至多两行的全部组合，保留至少四点，上界超过 4.2 的候选在表中标明。候选可能越过所选 pH 上限，以便显露选窗敏感度。R² 只描述已选点线性程度，结合残差、酸端覆盖与原始记录决定是否采信。窗口范围描述取点的影响，整套测量另有误差。本程序只计算酸端 F1。

## 数据、比对和阶段

Hansen Cave 2012-06-27 的 26 对累计计数与 pH 手录自附录 C。过滤样 100 mL，酸 1.60 eq/L，校正 1.010，仪器 800 counts/mL。论文用拐点法报告 203.0 counts、4.10 meq/L、205.2 mg/L。代入该端点得 4.1006 meq/L、约 205.2 mg/L，独立核对了单位链。本工具默认窗口与其相差约 −4.75 counts，这是两种端点估计的实样差异。[原始实验及报告](https://www.academia.edu/66118226/Investigating_vadose_zone_hydrology_in_alpine_karst_aquifers_using_quantitative_groundwater_tracing_methods_Timpanogos_Cave_National_Monument_Utah_County_Utah)

V0 命令 `python3 -B evidence/v0.py`。无选窗约束的试算表明将 pH 上限放宽到 5.5 会混入端点另一侧，结果低至 3.88424 meq/L。原始终端输出在 evidence/v0.txt。V1 增加格式检查、连续尾段/人工记录、敏感度和残差工作表，命令和示例见上方。待独立审查及进一步影响分析。立项目标、三个参照与范围见 AGREEMENT.md。
