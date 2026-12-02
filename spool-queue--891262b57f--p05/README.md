# 余丝排单

给 3D 打印工坊下一班次的交接单。值班员从切片结果抄下每份作业的估计克数，称取各卷扣除空盘的净重，留出余量，程序给每项已接作业指定一卷线材，同时列出排不下的项目和余料。适用于单材料、全程使用同一卷的 FDM 作业。

## 用自己的库存排一班

需要 Python 3.9 或更高版本，运行时仅使用 Python 标准库。复制两份 CSV 示例，替换数据行，保留表头。命令从本目录执行。

```sh
python3 -B spool_plan.py examples/spools.csv examples/jobs.csv
```

要保存交接单，把输出重定向到一个新文件，例如在上面的命令末尾加 `> monday-plan.json`。程序只读 CSV，称量或排队有变动时修改副本后即可重新排单。排单不扣除实际库存。

|表|需要填写的内容|
|---|---|
|spools.csv|每卷唯一 id、material、color、diameter_mm、net_g、reserve_g。净重包含预留线材。可接单容量等于净重减去预留克数。|
|jobs.csv|每项唯一 id、material、color、diameter_mm、grams、priority。一行代表一份完整作业。1 是最高优先级，3 是最低。|

重量允许非负整数或一位小数，作业重量必须大于零。直径单位为毫米，最多两位小数。材料、颜色忽略大小写、去掉首尾空白，作业颜色可以写 `*` 接受任一颜色。材料和直径必须相等。空队列、只有表头的空库存都是合法快照。

示例排进 4 项，共 160.2 g。把 B 卷给 handle，A 卷承接两只脚，完工后 A、B 卷分别留下 5.0 和 2.5 g 保留量。C 卷承接 window 后还剩 10.0 g 可用。查看 `assignments` 领取卷号，查看 `spools` 的 `remaining_g` 预计称量结果，其中包含 `reserve_g`。[示例交接单](evidence/shift.json)

|未排原因|如何处理|
|---|---|
|no_compatible_spool|当前库存没有同时满足材料、颜色和直径的卷。参考该行的规格和 new_spool_usable_g 备料。|
|single_spool_capacity|即使清空排班，任一兼容卷的初始可用重量都不足。相加两卷余料不能支持这一整份作业。|
|allocated_elsewhere|单独排该单可行。当前方案分配其他作业后，每一卷可用重量均不足。|

`shortfall_g` 是保持已接分配时，该作业与最接近的现有兼容卷之间的缺口。例如 tag 缺 2.0 g，但换用独立新卷至少要有 12.0 g 可用。每一行的缺口独立计算，共用同一卷时，几个缺口不能直接相加当采购量。

## 从真实切片估计接单

PrusaSlicer 项目的一则讨论中，neophyl 于 2025-01-06 贴出自己切片文件末尾的统计，其中总耗材估计 **6.47 g**。普通入口只接受 0.1 g，直接抄录这一数值会返回输入错误。用下列模式可以保留原始估计，并向上取至计划克数。[原始讨论，第一个 neophyl 回复](https://github.com/prusa3d/PrusaSlicer/issues/13915)

```sh
python3 -B spool_plan.py examples/modeled-spools.csv examples/slicer-jobs.csv --slicer-precision
```

输入 CSV 的 `grams` 取自上述公开实例。材料 PLA、直径 1.75 mm、优先级及两卷库存都是本项目为排班设定的情境。A、B 扣除保留量后各有 6.4 和 6.5 g。程序将 6.47 g 计划为 6.5 g 并选 B，保留其 1.0 g 预留。切片模式支持作业估计最多六位小数，包括不足 0.1 g 的正数。库存和保留量沿用原始称重精度。结果中的 `slicer_intake` 可逐单核对取整。现场打印及实耗未测量。[公开估计的工单输入](examples/slicer-jobs.csv) · [排单与估计记录](evidence/slicer-plan.json)

## 指定必须接的一单

对需要承诺交期的作业，先把它写入队列，再用其 ID 试排。程序以原排单为基准，返回两个可交接的方案，显示新增、延期、换卷，以及三个优先级的份数变化和总克数增减。输入没有写回，去掉参数即可回到基准。

```sh
python3 -B spool_plan.py examples/rush-spools.csv examples/rush-jobs.csv --force red-rush
python3 -B spool_plan.py examples/spools.csv examples/jobs.csv --force big
```

第一例中，red-rush 只能用红卷 A。接入后，handle 从 A 调到 B，blue-tag 延期。各优先级份数变化为 `[0, -1, 1]`，总耗材增加 3.0 g。约束是整单必须接入，其后仍优化原来的份数与克数；这些指标相同时，优先减少发生接单、延期或换卷变化的行数，最后按原队列和卷号决胜。`displaced` 记录这个具体方案延期的作业，等价方案可能保留不同的作业。[插单两案与差额](evidence/forced-plan.json)

第二例的 big 需要 99.0 g PETG。即使清空原排班，唯一匹配的 C 卷扣除预留也只有 40.2 g，单卷至少还缺 58.8 g。程序返回 `status=infeasible` 和逐卷的规格、初始可用量证据，`alternative` 为 null。这是有效的查询结果，退出码 0。缺少作业 ID 或搜索越界仍返回 2。[不可行插单证据](evidence/forced-infeasible.json)

## 选择依据与验收

排单依次最大化 1、2、3 级接单**份数**，最后最大化已接总克数。在全部这些数值相同的情况下，按输入队列依次决定，较小卷号优先，跳过排在卷号之后。卷号按字符串排序。同优先级中，较重作业有可能在克数决胜时优先。操作者可用优先级表示承诺，不含打印时长、换卷成本或机器占用情况。

精确搜索以“当前作业位置、每卷可用的十分之一克”为状态，对每种兼容且容得下的卷以及跳过作业都考虑一次。记忆化复用状态。每个状态保留得分最高的后续路径，对所有路径使用同一优先级顺序。一次最多 8 卷、20 单、120000 个状态。越界或输入错误返回状态码 2，标准输出为空；拆成多个班次需自行评估跨班的库存竞争。

```sh
python3 -B experiment.py
python3 -B -m unittest -v
python3 -B spool_plan.py examples/spools.csv examples/jobs.csv | diff - evidence/shift.json
```

V0 用 80 和 50 g 的卷排 50、40、40 g 三单，逐单首适法只接两单，枚举 8 种全排方案只找到 B、A、A。测试还逐一穷举 90 个固定种子小队列中的每一种分配，核对最优目标及平局顺序，在 0.1 g 单位下复核保留量、规格、三种拒单、空输入、重复 ID、状态与规模上限。[V0 输出](evidence/v0.json) · [验收用例](test_plan.py)

## 需求与参照

使用情境源自公开的线材跟踪实践。多次打印前一次性分配余料是否节省值班时间属于推断。除标明出处的 6.47 g 切片估计外，示例为人工构造，尚无真实工坊访谈、实称误差分布或实际打印成功率测量。

- Spoolman 建立卷料数据库并随打印进度调整库存。这里使用离线称量快照，在尚未开机时决定整组作业的用卷。[Spoolman 项目说明](https://github.com/Donkie/Spoolman)
- OctoPrint 的 FilamentManager 支持单次打印用量超过卷料时报警、库存导入导出。这里让多个作业先竞争同一库存，并保留未接原因。[FilamentManager 功能记录](https://plugins.octoprint.org/plugins/filamentmanager/)
- PrusaSlicer 将模型转为打印指令并提供预览。这里接受操作者从已切片作业取得的克数，可处理不同切片工具的人工导出。[PrusaSlicer 项目说明](https://github.com/prusa3d/PrusaSlicer)
- Spoolman 的 FAQ 记录了密度、直径和机器校准对用量追踪的影响。称重应扣除空盘，切片估计应计入裙边、支撑和冲洗消耗；按本工坊秤和工艺设置 reserve_g。[Spoolman 用量误差说明](https://github.com/Donkie/Spoolman/wiki/Frequently-Asked-Questions)

代码、人工样例和测试采用 MIT 许可。所列项目为设计参照，均无需安装。[许可证](LICENSE)
