# 砂锥测点复核

把砂锥、底板、砂批、标定日期与每个现场孔连起来，从放砂称量复算原位湿密度、干密度和可选压实度。交接档案携带原始字段、标定版本指纹、每个中间量及逐孔复核项。需要 Python 3.10+，仅使用标准库，运行时可离线。

## 从两张公开工作单开始

在本项目目录执行：

```sh
python cone.py audit examples/sddot.json -o sddot-audit.json
python cone.py reopen sddot-audit.json
python cone.py audit examples/calibration-day.json
python cone.py audit examples/exceptions.json
python -B -m unittest -v
```

第一条生成自含档案，第二条用档案里的称量重新计算并比对报告。最后一批有一个正常孔与五个故障孔，预期退出 1。已生成的[公开算例报告](demo/sddot.txt)、[可直接重开的档案](demo/sddot.audit.json)、[实称标定演算](demo/calibration-day.txt)和[故障孔记录](demo/exceptions.txt)可直接阅读。

|工作单测点|净孔砂 lb|孔体积 ft³|湿密度 lb/ft³|干基含水率|干密度 lb/ft³|压实度|
|---|---:|---:|---:|---:|---:|---:|
|2204846 粒料|7.95|0.0825|145.2|8.8%|133.5|100%|
|2204843 路堤土|3.16|0.0328|119.2|21.1%|98.4|96%|

两行来自 SDDOT 2024 Materials Manual，SD 105 的 DOT-41 表。孔 2204846 的连续精度湿密度约 145.26692 lb/ft³；按工作单先将孔体积舍入至 0.0825 ft³，得到 145.2。程序同时保留连续计算链和按这两张表的逐栏舍入链。公开算例只摘录可复核的事实数字，未附原表版面或手册，原出处未标示开放许可。两张表均无器具流水号、标定原始称量和含水盒皮；逐表占位 ID 仅供关联，程序使用表载含水率与砂密度，并保留这些限制。原创样例的称量和器具号为教学构造。[图 1，第 182 页](https://dot.sd.gov/media/23qptrdf/2024-sddot-materials-manual.pdf#page=182) · [图 2，第 183 页](https://dot.sd.gov/media/23qptrdf/2024-sddot-materials-manual.pdf#page=183)

## 将自己的记录录入批次

复制 [calibration-day.json](examples/calibration-day.json)，设置 `schema` 为 `sandcone/1`。质量单位支持 `g`、`kg`、`lb`，容积支持 `cm3`、`L`、`m3`、`ft3`，密度支持 `kg/m3`、`g/cm3`、`lb/ft3`。各单位写在所属记录上。可用十进制字符串保存精确称量。日期为 YYYY-MM-DD，校准起止两端均包含。

1. **标定。** 每个 `calibrations` 项给出唯一 `id`、`cone_id`、`plate_id`、`sand_lot`、`from`、`to`。实称模式 `weighed` 的 `cone_plate` 收录锥＋板空放称量，`vessel` 收录量器放砂称量。每次均写 `before`、`after`。当 `vessel_setup=cone_only` 时另录裸锥空放 `cone_only`，底板在量器上时则填 `cone_plate`。每次量器净砂 = 当次放砂量 − 相同安装的平均空放量；除以已校准的 `vessel_volume` 得标定砂密度，再取各次均值。给出各次结果、极差两端、样本标准差和变异系数。单次标定标记证据限制。已有报告的标定可填 `mode=reported`、`source`、`cone_plate`、`sand_density` 与单位。
2. **现场孔。** 每个 `holes` 项给出唯一孔号与日期、相同器具/砂批组合、`sand` 放砂前后质量，以及 `soil` 的 `net` 或 `gross`＋`tare`。孔砂 = 现场放砂量 − 平均锥板修正量，孔体积 = 孔砂 / 标定砂密度。可填独立记录的 `observed_hole_sand.net` 和测量允许绝对差 `tolerance`（均用本孔质量单位），超差停止派生量。未填独立称量时仅展示代数分解。
3. **含水样。** 含水样 `moisture.hole_id` 须与本孔相同。实称模式的干基含水比为 (湿总重 − 干总重) / (干总重 − 盒皮)；均使用含水项自己的 `mass_unit`。实称缺皮重时仍报告已算出的孔积和湿密度。引用独立报告可选 `reported`，同时给 `source`、`percent`、`basis`。湿基 `wet` 用 w/(1−w) 转换成干基，干基用 `dry`。
4. **密度与材料对照。** 湿密度 = 开挖湿土净重 / 孔体积；干密度 = 湿密度 / (1 + 干基含水比)。如需压实度，填写有编号的 `reference`，其 `material` 须匹配本孔 `material`，压实度为干密度 / 对应最大干密度 × 100%。`recorded_suitable` 表示用户已检查现场条件，`unreported` 保留数值并标记复核，其他条件（如孔壁坍塌、需超粒径修正）暂停出值。仅支持已知量器容积，水温/称水换算请先在独立标定记录中完成。
5. **版本选择。** 推荐每孔直接给 `calibration_id`，仍须核对器具、砂批及有效期。省略时仅接受日期及三个标识均符合且唯一的标定。重叠、无匹配、同号或无效标定均有诊断。往新批次添加新版本后，旧档案可继续重算。每项标定及整份输入的 SHA-256 按规范化 JSON 计算，核对记录一致性，签发日期及签名请由实验室保存。

## 如何读报告

`computed` 表示在所填条件下可计算；`review` 表示得到数值但引用了报告值、重复观测不足或现场条件未报；`blocked` 保留第一个阻挡的字段和此前已算量。修正该字段后重算以继续审查。程序不设置工程合同的验收阈值。终端为人读摘要，档案的 `input` 保存全部原始记录，`report.calibrations` 保存各次标定，`report.holes[].quantities` 保留 SI 量，`dot41` 提供四舍五入的英制交叉对照。

命令退出 0 表示已完成且没有阻断的孔或校准，可能有 `review`；1 表示生成的批次含阻断或无效标定；2 表示输入、文件或归档一致性失败。`-o` 使用同目录原子替换，输入与输出须选两个路径。JSON 散列支持意外修改检测；具备编辑整份档案能力的人也能重新计算摘要。

## 一次标定影响哪些孔

实称标定支持可选的 `sand_cv_limit_pct`。填本实验室对重复砂密度的样本变异系数上限（百分数），程序用样本标准差 / 平均值 × 100 逐孔对照。等于上限记 `within`；超限保留计算值，将所有引用该标定的孔标为 `review`。未填限值时仍逐孔显示 CV，标记 `no_limit` 待判。原始称量不足时标记 `unavailable`。示例的 2% 仅为演算设定，使用者可在自己的标定记录里填写实验室的判据。

```sh
python cone.py audit examples/dispersion.json -o dispersion-audit.json
python cone.py reopen dispersion-audit.json
```

[极端批次的逐孔报告](demo/dispersion.txt)使用三次标定砂密度 200、1600、3000 kg/m³。均值为 1600，CV 为 87.5%。同一组称量传到两个孔后，第一孔干密度最大绝对变化 787.5 kg/m³，第二孔为 700 kg/m³；每孔均保留并列的第一、三次量器称量。

每个实称标定按实际安装，依次省略锥板、裸锥（量器使用时）和量器组中的每一笔前后称量。其余称量保留，重新求锥板修正、标定砂密度、每孔孔积和干密度。编号从 1 开始，`vessel[3]` 即该标定原始 `vessel` 列表的第三次称量。`report.calibrations[].omissions` 给出重算标定，`report.holes[].influence.trials` 给出对应干密度、相对基准的带符号差值，以及有独立孔砂称量时的闭合差。[完整可重开档案](demo/dispersion.audit.json)

每个数值均表示假设少一笔原始称量时的敏感性。若这改变了独立孔砂闭合，假设行会标记 `closure_within_tolerance=false`。净砂非正的假设单列错误，`partial` 的最大值仅涵盖可以计算的情形；任何一组只有一次称量时，会列入 `singleton_groups`。仅有发布值的工作单报告 `reported_only`。实际工作单的称量和基准干密度始终保存在同一档案中。

新版档案使用 `sandcone-archive/3`。每一条带符号的干密度变化按统一 SI 单位四舍五入至 0.000000000001 kg/m³，再取绝对值并比较最大来源。这个分辨率仅用于变化值和归因，现场数据的精度取决于实际器具。历史档案 `/1`、`/2` 按建档时算法回读，对原报告逐栏校验。若要给历史数据做新版分析，可以把档案的 `input` 对象另存为批次 JSON，再用 `audit` 写入新文件。

立项假设与三个产品参照见 [DESIGN](DESIGN.md)。环境、独立基线与命令回读见[验证记录](docs/evidence/README.md)。

[独立评审与修复复验](reviews/README.md)

[本批数据、作品材料和依赖的来源与使用条件](../_lab/batches/20261202-05fda3b412/sources.md)
