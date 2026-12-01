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

使用情境源自公开的线材跟踪实践。多次打印前一次性分配余料是否节省值班时间属于推断。示例为人工构造，尚无真实工坊访谈、实称误差分布或实际打印成功率测量。

- Spoolman 建立卷料数据库并随打印进度调整库存。这里使用离线称量快照，在尚未开机时决定整组作业的用卷。[Spoolman 项目说明](https://github.com/Donkie/Spoolman)
- OctoPrint 的 FilamentManager 支持单次打印用量超过卷料时报警、库存导入导出。这里让多个作业先竞争同一库存，并保留未接原因。[FilamentManager 功能记录](https://plugins.octoprint.org/plugins/filamentmanager/)
- PrusaSlicer 将模型转为打印指令并提供预览。这里接受操作者从已切片作业取得的克数，可处理不同切片工具的人工导出。[PrusaSlicer 项目说明](https://github.com/prusa3d/PrusaSlicer)
- Spoolman 的 FAQ 记录了密度、直径和机器校准对用量追踪的影响。称重应扣除空盘，切片估计应计入裙边、支撑和冲洗消耗；按本工坊秤和工艺设置 reserve_g。[Spoolman 用量误差说明](https://github.com/Donkie/Spoolman/wiki/Frequently-Asked-Questions)

代码、人工样例和测试采用 MIT 许可。所列项目为设计参照，均无需安装。[许可证](LICENSE)
