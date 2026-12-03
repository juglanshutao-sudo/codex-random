# Pollen Sumbook · 古生态花粉计数核算簿

面对同一深度的两份制样，应该用哪一份的石松批次和体积？这个离线命令行工具按制样保留镜检底稿，计算分类群相对丰度（%）与单位体积浓度（grains/cm³）。合作者可以从导出的任何一行找回同一制样的计数、计数范围、分母规则与批次，然后换一套分类表重算。

运行需要 Python 3.10 或更新版本。所有命令在本目录执行，无需安装包。先体验三个深度的缺测情形和两种分母。

```bash
python3 demo/run.py
python3 pollen.py check examples/furamoos
python3 pollen.py trace examples/core A Pinus
```

## 用自己的记录工作

复制 `examples/core` 的五张必需表，使用 UTF-8 CSV。表头给出单位，可调整列顺序。

| 文件 | 一行的含义与填写方式 |
| --- | --- |
| preparations.csv | 独立制样。prep_id 全项目唯一；core + sample_id 确定样品和深度（cm），可对应多份制样。volume_cm3 为正体积，batch_id 连接批次，tablets 为加入的整片数。缺测可留空。 |
| batches.csv | 标记片批次及每片孢子数的实测批次均值。没有批次可只留表头。已经填了批次 ID 就需建对应记录，未知的均值可留空。 |
| scopes.csv | 一份制样的一段镜检。scope_id 在制样中唯一，同一玻片的视野编号为正整数，两端都计入，范围不能交叠。marker_count 为这一段实际观察到的整粒标记数。只有历史汇总时可同时留空 first_field、last_field，该制样只能使用这一条范围。 |
| counts.csv | 每个制样 × 范围 × 分类群至多一行。count 是非负十进制定量，支持作者已作半粒折算的计数。确实观察到零填 0；没有检查该类群或记录缺失，留空或不写该行。 |
| policy.csv | 每个分类群一行。in_sum 的 1 表示纳入花粉和，0 表示排除。definition 写纳入、排除的研究依据。至少纳入一类。使用互不重叠的类群构建分母；源表的 AP、AIP 等汇总行不应与其组成项同时相加。 |

```bash
python3 pollen.py import examples/core my-ledger
python3 pollen.py export my-ledger results
python3 pollen.py trace results/inputs A Pinus
python3 pollen.py export my-ledger results-with-sedges --policy examples/core/with-sedges.csv
```

输出使用新目录，以便保留不同审核版本。`import` 验证后按原字节归档全部必需 CSV。`export` 生成按岩芯、数值深度、制样排序的 `profile.csv` 长表，每种分类群分别有百分比和浓度行，附单位与状态。`audit.csv` 对应每个分类群列明计算输入；`missing.csv` 将每项失效原因单独成行；`inputs/` 保留本次使用的 CSV 与分类表，`inputs.sha256.json` 记录输入摘要。`trace` 展开每段镜检、逐项花粉和组成和对应 CSV 行号。用预先给定的制样与分类群 ID 也能检索真实岩芯，例如 `python3 pollen.py trace examples/furamoos FU-2 Pinus`。

## 如何读数

每份制样内先合计互不重叠视野的计数。设目标分类群计数为 N，分类表纳入项总计为 S，实测石松为 M，加入片数为 T，每片均值为 B，体积为 V。

- 相对丰度 = 100 × N / S。对于分母以外的分类群，结果表示相对于所选花粉和的量，因此可能超过 100%。
- 浓度 = N × T × B / (M × V)。训练制样 A 的 100 粒目标、40 粒实测标记、1 片 × 20000 与 2 cm³ 得到 25000 grains/cm³。把莎草计入，Pinus 由 50% 降至 40%，浓度仍为 25000。
- 任何一段镜检的目标缺测会使该制样该类群的两项结果留空。分母成员缺测使该制样所有百分比留空，其他已知分类群仍可算浓度。标记缺测、实数为零分别记录。独立制样的重复深度会分别导出。
- `no_scope` 表示无镜检范围，`target_unobserved` 表示目标缺测，`pollen_sum_incomplete/zero` 对应花粉和不完整或为零。`marker_unobserved/zero` 对应标记未知或为零，`dose_unknown/zero` 对应加入量未知或为零，`volume_unknown` 表示精确体积未知。
- 输入以十进制分数计算，CSV 中非整数按 15 位有效数字输出。浓度是体积基准上的点估计；批次误差、计数抽样误差、年代及沉积通量需另行建模。

## 公开数据与边界

随附 Kern 等人发表于 2021 年的 Füramoos 数据论文原始附件。原表有 144 个具名深度，展示选定分类群、石松计数和部分汇总。论文的陆生花粉和排除了莎草、水生类群及其他非花粉孢粉形态，附件未逐项列出所有纳入类群。示例以 Picea + Pinus 构造可直接从原始计数重建的子和。未发表每份制样的精确体积，保留原计数与标记批次，实际浓度留空。

将两属的原计数比例与同一深度的发表百分比按两属重新标准化后比较，134/144 层在 10⁻⁹ 个百分点内一致，10 层有差异。FU-5_1 深度 21 cm，原计数给 44.4444%，从发表百分比换算得到 27.8351%。两张表按同一标本 ID **和**深度配对；此处保留原行，未确定差异原因。FU-1 的 AP 计数与其百分比可反推共同陆生和约 306，留出的 Picea 与 Pinus 按此分别复算为 38.562091503% 与 9.150326797%。反推使用了发表的 AP 比例，独立性限于留出的两个分类群。[数据来源及许可](sources/README.md) · [逐行对照](evidence/public/public-crosscheck.csv)

```bash
python3 tools/furamoos.py build rebuilt-furamoos
python3 tools/furamoos.py verify public-check
python3 evidence/v0_probe.py
python3 tests/test_ledger.py
```

[实跑示例](demo/transcript.txt) · [阶段记录](evidence/V1.md) · [软件许可证](LICENSE)

## 审查后的改进

V2 可区分已知投入零片和未知剂量，追溯记录注明制样、批次与分母政策的来源行。V3 直接在相同计数上对照两套分母定义，逐项列出百分比、增减分类与缺失原因。运行 `python compare_sums.py examples/core examples/core/with-sedges.csv`。训练样本 A 加入莎草科后分母由 200 变 250，松属由 50% 变 40%，原计数不变。[对照输出](evidence/v3/comparison.csv)

[独立评审与复验记录](reviews/README.md)
