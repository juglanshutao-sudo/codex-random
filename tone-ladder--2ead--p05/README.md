# 墨阶回正 · Tone Ladder

给单色制版作业算一张补偿节点表，再把第二次印刷的密度读数与目标对齐。样例中，原稿 50% 原来印成 80% 表观网点。要印到 68.7%，算出的制版输入是 41.92857%。第二批模拟样张在此节点得到 69.47446%，偏差 +0.77446 个百分点。

## 跑一单

在本目录运行，使用 Python 3.10 或更新版本，仅用标准库。输出路径须为新目录。第二次印刷前先运行第一条命令，按其节点制版。拿到复测表再运行第二条。

```bash
python tone.py examples/baseline.csv --target examples/target.csv --out build/first
python tone.py examples/baseline.csv --target examples/target.csv --reprint examples/reprint.csv --out build/proof
python verify_lut.py build/proof
```

本例有两个批号，每批三张样张，每张七个阶梯。两次测量都由独立的样例生成脚本合成。五个可配对的中间阶上，最大绝对偏差从 11.300 降到 0.774 个百分点。这是算法演示。另附一份真实发布的行业特性数据，供核查公开数据上的模型行为，详见下文。可直接查阅已运行的[节点表](evidence/v3-example/lut.csv)、[逐阶比较](evidence/v3-example/comparison.csv)和[批次记录](evidence/v3-example/run.json)。

## 换成车间数据

从 [baseline.csv](examples/baseline.csv) 复制表头。CSV 采用 UTF-8，可带 BOM，小数点用句点。原稿名义输入和制版输入采用 0–100 百分刻度，反射密度采用以 10 为底的 D 值，程序接受 0–6 D。

| 列 | 填写方法 |
|---|---|
| condition, paper, ink, screen | 一个作业条件标识、纸张、单一油墨、加网条件。改变任一条件请另行校准。 |
| measurement | 密度计状态、滤色与测量设置标识；两批保持同一设置。 |
| batch, sheet | 批号与样张编号。每个输入表只放一个批次，复印使用新批号。 |
| nominal_pct | 原始阶梯标签，用于按同一原稿位置比较两次印刷。 |
| plate_pct | 此次实际制版节点。基准印刷必须等于原稿标签，复印与导出节点的允许差为 0.00501 个百分点，可四舍五入至百分刻度两位小数。 |
| density_D | 在当前样张这一阶梯的反射密度。每张均须包含 0% 纸白和 100% 实地，并保证实地密度大于纸白。可重复读同一阶。 |

选择目标时可编辑 [target.csv](examples/target.csv) 的原稿阶梯、目标表观网点两列，须含 (0,0)、(100,100) 和至少一个中间节点；同一原稿位置只能出现一次，目标必须非降。省略 `--target` 可在所有基准阶梯上使用线性目标。省略 `--reprint` 可先导出节点。复印允许只测一部分目标阶梯，但每张仍需纸白和实地，整批至少有一个中间阶。

## 读输出

| 文件 | 如何使用 |
|---|---|
| lut.csv | 将原稿 nominal_pct 映射到 plate_pct；target_pct 与 predicted_pct 为印刷表观面积。plate_low_pct / plate_high_pct 标出整个反演区间，内部节点使用中点，端点保留 0 或 100。 |
| curve.csv | 每个原始制版输入对应的有效读数个数、表观面积均值、单调拟合、最小值和最大值。可定位重复性问题和拟合调整。 |
| sensitivity.csv | 逐张去除基准样张后重算每个目标节点。可比较入版值、平台上下界及相对全批的有符号变化。 |
| normalized.csv | 按批号和样张保留每次读数与换算面积，可追到某一张纸。 |
| comparison.csv | 比较原稿同一阶梯的实读均值，带符号偏差为实读减目标，单位为百分点。空白表示该阶缺少读数。 |
| run.json | 条件、源文件名与 SHA-256、各张纸白和实地、单位、质量提示及各批可配对中间阶的最大和平均绝对偏差。 |

某张样张影响了多少制版补偿，可查看 sensitivity.csv。每次删去整张纸的全部读数，从其余样张各自已归一化的读数重新汇总、单调拟合和反演。在样例中，省去 S1 使原稿 75% 的制版输入从 61.364% 变为 61.126%，变化 −0.237 个百分点。run.json 仅在仍含全部原始基准节点的留出结果中比较最大绝对变化；它描述本批对单张样张的敏感度，不能当作预测置信区间或下批误差。

缺少部分基准节点时，仍可从剩余节点插值，结果逐行标为 reduced grid，详细缺失节点在 run.json 中。仅剩端点或只有一套输入时没有可估算的变化，数值留空。表中 unresolvable inverse 表示有限精度下无法导出满足目标的制版节点。

把整个输出目录作为一张校准单归档。终端的 improved / worse / unchanged 由覆盖到的中间阶中最大绝对误差决定，分母为目标中间阶的总数。单个阶梯是否退步要看 comparison.csv。拟合曲线上的预测可以精确回代，物理效果须靠另一次制版、试印与测量检验。

## 计算与边界

将反射密度换为 `R=10^(-D)`，在本张用 `100 × (R纸白 − R阶梯) / (R纸白 − R实地)` 计算 Murray–Davies 表观网点。端点重复时分别平均其反射率。各读数先按本张纸归一化，再按原稿阶梯汇总，重复测量每行权重为一。用加权相邻违例合并算法拟合非降序列，固定纸白为 0、实地为 100，越界的中间拟合值截到此范围。测得的越界值与曲线调整均保留用于复核。

在相邻阶梯间做分段线性插值与反求；平台以 1e−8 个百分点识别。密度归一化会影响浅印、实地读数不稳定的样张，请对照 run.json 的端点及原始读数。补偿表为离散模型；高光最小网点、设备量化、ICC 多色管理和跨墨色套印不在当前范围。匹配批号、条件名称与版节点只能核对输入记录，不能鉴别仪器是否校准。

## 用公开行业数据运行

```bash
python tone.py examples/gracol/reference.csv --out build/gracol
python verify_lut.py build/gracol
```

这条命令读取 ANSI CGATS/GRACoL TR 006-2007 的纯 K 特性阶梯。依据公开 XYZ 的 Y 推导密度，21 个不同输入节点均经独立正向回代，50% 输入对应 69.704% 模型表观面积。材料只有一套特性数据，报告把留出分析和复印结果标为不可评估。原始 Y、样本编号、推导公式、注册来源和重建步骤见[数据说明](examples/gracol/README.md)。

## 复验

```bash
python -m unittest -v
python probe.py
python verify_lut.py evidence/v3-example
```

[生成样本](examples/make_samples.py) 使用独立设定的分段印刷响应、变化的纸白和实地、复印漂移与样张波动。运行 `python examples/make_samples.py` 可重新生成原始 CSV。独立核验器只回读导出的数字，逐段正向计算平台两端及选定制版节点。它验证数学一致性，不能代替复印或核实机台曲线。[工艺参照与范围](docs/references.md) · [阶段证据](docs/stages.md)

## 发布与独立复验

[独立审查与修正记录](reviews/independent.md) · [可直接查看的成果](evidence/v3-cli.txt) · [三项参照及选题依据](../_lab/batches/20261202-2ead8e54c8/briefs/P05.json)

公开印刷特性值的来源、技术报告署名与派生数据条件见[数据说明](examples/gracol/README.md)。

本项目的最终源码、数据和实测记录与提交 `c132e2481504` 对应。各阶段清单保留当时版本的指纹，发布后的归档文件可用[整包校验](../_lab/batches/20261202-2ead8e54c8/verification/)核对。
