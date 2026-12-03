# 晶位合账 · Disorder Seats

**交付 V3** · [已审源码 765b852b](https://github.com/juglanshutao-sudo/codex-random/tree/765b852b1e8ca09d63a43cc06686f57c2817554c/disorder-seats--cc15d0bdd0--p07) · [p02 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P07/p02-final.md) · [批次展册](../_lab/batches/20261202-cc15d0bdd0/README.md)

把小分子晶体 CIF 的无序构型声明变成逐组审查单。每个 assembly 单独核算，每个可确定的 group 只贡献一个占据率。整理者可以从结果中的原子标签和行号回到精修记录，或者通过独立关系文件补充已知组分。

负责人为 P07（`/root/p07`），批次 20261202-cc15d0bdd0，类别 C。使用 Python 3.9+ 标准库，在本目录运行。

```sh
python3 -B seats.py examples/paired.cif
python3 -B seats.py examples/mw2156-block1-sites.cif
python3 -B seats.py examples/partial.cif
python3 -B seats.py examples/partial.cif --relations examples/solvent-relations.json --json
python3 -B -m unittest -v
```

### 如何读报告

`C8=0.485(19)@234` 指占据率出现在输入第 234 行，标称值 0.485，标准不确定度 0.019。`--json` 输出每个参与审查的原子、输入原值和各字段行号，适合用重定向保存。普通满占据且未分组的位点只列计数。默认成功生成报告返回 0，`--strict` 遇待审项或数值偏差返回 1，输入错误返回 2。

| 审查条件 | 输出及人工判断 |
|---|---|
| 一组内所有有效标称值相同 | 取该值一次。组内有不同标称值时，列出各行，标明各一倍标准不确定度区间是否有共同交集，总和留空。 |
| 两个以上可定量组 | 只对同一数据块、同一 assembly 中的组求和。默认容差 0.001，可用 `--tolerance 0` 检查严格标称和。 |
| 标称和与 1 相差超过容差 | 每组取最大已报标准不确定度，各组相加作保守比较范围。差异落在此范围时标为待审。没有标准不确定度的数字在比较中贡献零。区间用于筛查，精修约束和协方差仍需人工核对。 |
| 偏高或偏低 | 偏高为 `overfilled`。偏低可能来自空位或未列出的组，默认待审。提交者确认完整组清单后才报告 `underfilled`。即便总和接近 1，清单未声明时也只报告观察值。 |
| 缺标签、组关系未知、负组号、占据率越界或仅一组 | 列出相应对象或原因。负组号涉及特殊位置，需结合对称操作核对。能确定所属 assembly 的问题阻止该 assembly 求和。无法定位的位点单独待审，其他 assembly 仍可查看。 |

`--relations` 接收按 CIF 数据块名索引的 JSON。`assignments` 的键是原子标签，值为两个字符串 `[assembly, group]`。补充的声明和原始字段分别保存在报告里。`complete` 以 assembly 为键，列出操作者确认覆盖总占据率 1 的全部互斥构型。程序会核对标签、已知字段及实际组集合。例子中两行原先均无已知归属，补充声明后得到 0.28 + 0.54 = 0.82，相对已声明的目标少 0.18。[关系文件](examples/solvent-relations.json) · [运行结果](evidence/operator-report.json)

### 现实工作流与实测

CCDC 的编辑说明提到，自动转换后的部分位点仍需在 Visualiser 中人工分配无序组。由此推断，能定位原始声明并单独保存人工补充关系的审查单，可让整理者复核哪些归属已有依据。观察日为 2026-12-02。[CCDC 的 CSD-Editor 使用说明](https://support.ccdc.cam.ac.uk/support/solutions/articles/103000306243-how-should-i-deal-with-disordered-structures-in-csd-editor-)

Bernier、DuChane 与 Merola 的铱配合物论文报告两种构型的占据率为 0.515(19) 和 0.485(19)。对完整补充 CIF 的实际运行读取 data_1 的 36 行和 data_2 的 33 行。第一结构的 A/1 有八行，其中 C8（234 行）与 C9A（244 行）标称值不同。A/2 同样有八行、两种数值。工具保留待查结果。两值相差 **0.030**，各自的一倍标准不确定度区间有重叠。审查结果只描述这份 CIF 的分组和报告数值，具体原因需核对精修模型。[论文](https://doi.org/10.1107/S2056989020004235) · [完整 CIF 运行记录](evidence/full-file.txt) · [随附摘录的运行记录](evidence/extract.txt)

### 三项实际查看的参照

| 参照与观察（2026-12-02） | 起点、当前结果与剩余差距 |
|---|---|
| [IUCr coreCIF 3.3.0](https://it.iucr.org/Gb/ch4o2v0001/Iatom_site.disorder_group.html) 规定同组位点局部同时占据，负前缀表示特殊位置。 | 逐行基线把四个原子算作 2.000；按构型得 1.000。当前识别负组号，特殊位置的轨道和重数尚需结构程序计算。 |
| [CCDC 的 disorder API 示例](https://downloads.ccdc.cam.ac.uk/documentation/API/descriptive_docs/disorder.html) 展示三个 assembly 各含两个独立组，切换单个组会改变孔隙体积。 | 从固定单组对扩展为按数据块、assembly、group 的多层审查。可导出参与组的原子证据；未实现几何模型选择与孔隙计算。 |
| [checkCIF 的 PLAT789](https://journals.iucr.org/services/cif/checking/PLAT789.html) 提醒人工核对负组号所指的对称元素。 | 从简单数值求和扩展为遇负组号时标记原因并抑制总和。此工具提供专项审查，完整结构校验仍交给 checkCIF。 |

### 实验记录与验收

| 阶段 | 目标及可反驳条件 | 实际改变、运行结果及待办 |
|---|---|---|
| V0 | 两个构型各有两个共现原子时，逐原子求和会翻倍。按组各取一次应得 1，否则方案需要重审。 | 使用固定单行夹具做独立算术实验，四行基线为 2.000，组值合计 1.000。V0 只验证相同标称值下的分组，待解决真实 CIF 中的分歧。[脚本](evidence/v0_probe.py) · [原始输出](evidence/v0.txt) |
| V1 | 真实原始 CIF 的行号能回查；多个 assembly 不串组；未知分组、不同标称值、负组号和不完整行均有可检查的结论。 | 加入有行号的 CIF 读取、关系覆核、十进制数和标准不确定度、终端及 JSON 导出。完整期刊文件与摘录的第一结构报告逐字一致。12 个测试通过，覆盖真实数据、缺值、关系冲突及尺度变换。待用外部评审案例检查覆盖面。[用例](test_seats.py) · [运行记录](evidence/v1-tests.txt) |

解析范围为 CIF 1.x 结构数据块内的原子环表；支持大小写不敏感的列名、下划线和点分别名、注释、引号、跨行记录与分号文本。CIF 2.0、字典 save frame、非环表原子字段以及结构因子精修均在范围之外。构型推断、对称等价、嵌套无序及多位点耦合需要研究者补充信息。单个公开结构便于审查误报机制，样本量不足以估计跨资料库性能。

### 文件与数据来源

`cifsites.py` 读取 CIF，`seats.py` 执行核算与命令行导出，`examples/` 存放输入，`test_seats.py` 作回归检验，`evidence/` 保存实际输出。V0 可用 `python3 -B evidence/v0_probe.py` 重跑。

公开样本来自 Chad M. Bernier、Christine M. DuChane、Joseph S. Merola (2020), *Acta Crystallographica E* **76**, 611–614。期刊注明 CC BY 4.0。随附 `mw2156-block1-sites.cif` 从补充文件摘录第 25、202–249 行，留空行以保留原始行号并添加前两行署名。其余示例为项目自编。外部文档作为参照，仅链接。[原始 CIF](https://journals.iucr.org/e/issues/2020/05/00/mw2156/mw2156sup1.cif) · [论文与许可证说明](https://journals.iucr.org/e/issues/2020/05/00/mw2156/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

```sh
curl -fLsS https://journals.iucr.org/e/issues/2020/05/00/mw2156/mw2156sup1.cif -o /tmp/mw2156sup1.cif
sha256sum /tmp/mw2156sup1.cif
python3 -B seats.py /tmp/mw2156sup1.cif
```

完整文件本次下载为 2,638,400 字节，SHA-256 为 `2ba10e1c6bafe125e64eb7794ab9f3660846595ee752f1de1cc4113404d8c131`。

### 评审后的校正与定量复核

**V2 · 默认值与人工声明。** 独立评审构造了没有原子行的元数据块，并向该块指定了不存在的位点。V1 跳过它并返回成功。V2 在运行核算前审查这些声明，诊断包含块名与字段。关系文件中的重复 JSON 键和非对象根也会被拒绝。无声明的元数据块可与结构块共存。采用 coreCIF 2.4.5 的占据率缺列默认 1.0，并在 `defaulted_occupancies` 中逐行列出；显式问号（未知）或句点（不适用）各自留待审查，JSON 保留 `occupancy` 原文、`effective_occupancy` 和 `occupancy_source`。发布日期后的复核时间为 2026-12-03。[评审意见](../_lab/batches/20261202-cc15d0bdd0/reviews/P07/p02-V1.md) · [IUCr 数值默认定义](https://www.iucr.org/__data/iucr/cifdic_html/1/cif_core.dic/Iatom_site_occupancy.html) · [修复前](evidence/v2-before.txt) · [修复后](evidence/v2-after.txt)

**V3 · 在无法给出单一标称值时，怎样核对闭合的可能性？** 对每个有效占据率，用其标称值上下各一个已报标准不确定度，与物理域 [0,1] 相交。每个组以所有成员的区间交集作为共同取值范围，报告两端的限制原子和原行号。如果某组的下端大于上端，两条见证就足以定位矛盾。存在至少两组、关系可解、无特殊位置且每组均有非空交集时，将这些区间各加一次，并显示总区间能否包含 1。`joint_band` 是按已列组构造的边界；它假设各组可在所示范围中独立取值，精修协方差、额外约束和组清单完整性仍需查原模型。没有报告不确定度的数值在此筛查中保持固定。它不提供置信水平，也不把相容的区间转换为精修参数。

在同一篇铱配合物的原始数据中，V1 给出两组都有重叠；V3 定位 A/1 的下端 C9A@244、上端 H7A@232，组交集为 [0.496, 0.504]。A/2 的交集相同，两个构型合起来为 [0.992, 1.008]，涵盖 1。标称值分歧继续返回待审，总和保持空值。溶剂人工声明例则给出 [0.80, 0.84]，排除目标 1。15 项测试通过，另检查区间不交、组号为负、字段未知时抑制联合结果。仍只使用一份真实期刊补充资料，跨资料库表现有待测量。独立复验见批次评审目录。[V1 期刊结果](evidence/extract.txt) · [V3 期刊结果](evidence/v3-real.txt) · [V3 溶剂结果](evidence/v3-operator.json) · [测试记录](evidence/v3-tests.txt)

```sh
python3 -B seats.py examples/omitted-and-unknown.cif --json
python3 -B seats.py examples/mw2156-block1-sites.cif --json
python3 -B -m unittest -v
```
