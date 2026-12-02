# Rate Rehearsal · 节拍排演

一条分帧流水线每次打包产生 2 个样本，凑满 3 个样本才能交给下一站。下一站又向打包器返还额度。给环路 4 个额度时，流水线恰好能跑完一轮；减为 3 个，第一包依然能发出，随后两站都得等。这个本地命令行工具让设计者逐步查看固定速率数据流（SDF）中每条 FIFO 的令牌数，保存一次排程的证据，并单独回放核验。

## 在本目录运行

只需要 Python 3.10+ 标准库。输入、模型和结果均在本地。

```bash
python3 -B rate.py analyze examples/framer.json --trace -o /tmp/framer-proof.json
python3 -B rate.py verify examples/framer.json /tmp/framer-proof.json --trace
python3 -B rate.py analyze examples/short.json --trace
python3 -B rate.py analyze examples/conflict.json
```

成功分析一个图或验证一份有效结论返回 0，包括成功解释阻塞和失衡。文件错误、超出规格或证书无效返回 2。脚本可以从证书的 `status` 字段读取 `periodic`、`blocked` 或 `inconsistent`。模型文件路径与证书输出路径必须不同。已有证书文件可由 `-o` 更新。

| 示例 | 分帧器每次返还的额度 | 初始额度 | 可核验结果 |
|---|---:|---:|---|
| framer | 3 | 4 | 打包 3 次，成帧 2 次。先后执行 Pack、Pack、Frame、Pack、Frame，两条队列峰值均为 4。 |
| short | 3 | 3 | Pack 执行一次后还有 2 个样本、1 个额度。Frame 差 1 个样本，Pack 差 1 个额度。 |
| conflict | 2 | 4 | 样本边要求 Frame/Pack = 2/3，反向额度边要求该比值为 1。调整初始令牌无法消除此矛盾。 |

以上三次运行的原始证书和逐步读数在 [evidence](evidence)。最后一例的闭合游走从 Pack 逆向经过 credits，再逆向经过 samples 返回 Pack，比率乘积为 3/2。与自身相比的执行次数比本应为 1。

## 输入与执行语义

`actors` 是有序的 actor 名称列表。存在多个可执行 actor 时，取列表中第一个仍有配额的 actor。`channels` 是 FIFO 列表。每一项指定独立名称 `name`、写入端 `src`、读取端 `dst`、每次写入量 `prod`、每次读取量 `cons` 以及可省略的初始量 `initial`（默认 0）。完整输入见 [framer.json](examples/framer.json)。

生产和消费率必须为正整数，初始量可以为零。每个 actor 可以有多个输入和输出。一轮启动前检查其所有输入，对同一 actor 的自环也必须先有足量令牌，再执行本次读取与产出。多个 FIFO 可以连接同一对 actor。互不连通的分量各自运行一个最简周期，孤立 actor 执行一次。输入限 1–32 个 actor、96 条 FIFO、每项数值不超过 10¹²。名称使用长度不超过 40 的 ASCII 标识符，文件上限 4 MB，显式展开的周期上限 20,000 次。超限会给出独立错误。

模型采用单处理器顺序执行、固定读写量和无限容量 FIFO。每条边的峰值包含初始状态以及每次原子执行后的占用，单位为令牌。峰值适用于证书中的顺序。运行耗时、字节数、物理带宽和多核重叠执行需要额外的模型。

## 怎样核验证书

1. 每条边要求 `q[src] × prod = q[dst] × cons`。分析器沿无向连通分量传播精确分数，统一分母，再按公约数约分。遇到冲突时，输出带方向的通道闭合游走，供验证器独立检查比率乘积。
2. 可平衡时，每次执行一个输入就绪且尚有次数配额的 actor。证书记录顺序、最终占用、逐边峰值、剩余次数和全部缺口。哈希绑定标准化 JSON 模型，包括优先顺序，空格与字段排列不影响摘要。
3. 独立验证器核对每条边的整数方程和每个分量的最简性。每次执行前检查库存，执行后用“初始量 + 写入方累计次数 × 生产率 − 读取方累计次数 × 消费率”重建各边占用。完整周期须用完配额并返回初态；阻塞前缀须使每个未完成 actor 至少有一条输入不足。证书只证明合法顺序；其他满足约束的执行顺序也可核验。正确停在初态的完整周期可无限重复。

## 版本记录及实验

| 版本 | 目标与实现 | 复现与证据 | 仍待验证 |
|---|---|---|---|
| V0 | 用专门的双 actor 计算检验三种相近模型的手算预期。 | `python3 -B evidence/spike.py`，对照 [v0.json](evidence/v0.json)。 | 任意拓扑、分量和信道次序。 |
| V1 | 通用 JSON 图、精确比率传播、优先级排程、反例闭环、证书导出与独立回放。 | `python3 -B -m unittest -v`；`python3 -B evidence/oracle.py` 可重现 [oracle.json](evidence/oracle.json)。 | 实际固件的内存布局、处理时延和用户评审所需时间。 |

独立小图对照枚举双向环上 1–3 的四项速率、两条边各 0–3 的初始量。参考程序在有限整数网格中直接找最小次数对，再用广度搜索探索全部合法的执行次数状态。1,296 个输入分别试两种 actor 优先级，共得到 332 次完整周期、148 次阻塞、2,112 次失衡，与分析器逐例一致。单元测试另含零初始令牌、自环、平行边、不连通图、错误输入、展开上限和篡改证书。这个枚举只覆盖双 actor 的上述范围。

## 依据与用途

查阅日期为 2026-12-01。Ptolemy II 的工程文档描述了设计者必须处理的两类实际建模错误：速率无整数解，或有解但反馈环中缺少足以启动的令牌。SDF³ 的工具手册将重复向量和存储／吞吐分析作为可执行的工作流程。由此选取“改一个额度后解释第一处阻塞”的任务；此版本尚未开展访谈或实测设计团队的使用效果。

- Lee 与 Messerschmitt 的静态调度论文证明了在指定 SDF 假设下，按配额逐个选择就绪 actor 的 class-S 算法能够找到存在的可执行周期。论文讨论多处理器调度，本工具使用其中的顺序模型来解释阻塞。[原论文](https://ptolemy.berkeley.edu/publications/papers/87/staticscheduling/staticscheduling.pdf)
- Ptolemy II SDFScheduler 的 API 说明将最少执行次数与缓冲区大小区分开，并说明初始令牌可以解除循环依赖。本工具把每个队列的实际峰值和执行顺序一同存证。[Ptolemy II 文档](https://ptolemy.berkeley.edu/ptolemyII/ptII11.0/ptII11.0.1/doc/codeDoc/ptolemy/domains/sdf/kernel/SDFScheduler.html)
- SDF³ 的示例展示了初始令牌不改变速率平衡、执行次数与存储／吞吐设计空间。它适合研究优化问题；本工具针对一条具体顺序输出可逐步核查的库存记录。[SDF³ 分析手册](https://sstuijk.estue.nl/tools/sdf3/manuals/moc/sdf/analyze.html)
- 德州大学 EE382C 的讲义解释了每个 actor 达到配额后的停用条件，可用于手工跟踪本例和检查受限前缀。[EE382C 讲义](https://users.ece.utexas.edu/~bevans/courses/ee382c/lectures/17_sdf/intro_sdf_scheduling.html)

代码、输入图、说明和数据均为此项目原创。论文与手册仅用于核对模型定义，未复制第三方代码、图表或模型。原创内容按 [MIT 许可证](LICENSE) 提供。

### V2 · 证书写入修正

独立评审在 Linux 上观察到 V1 替换目标证书时，临时文件的写入句柄仍然打开。V2 完成写入并关闭句柄后才替换，失败时删除临时文件并保留先前证书。回归用例先在 V1 复现打开句柄，再模拟拒绝替换和正常替换两种结果。用 `python3 -B -m unittest -v test_output` 复现。本次运行平台为 Linux / CPython 3.12.14，Windows 原生文件系统行为未经实机验证。

### V3 · 为独立 FIFO 分配最少令牌槽

如果每条队列各有一块专用存储，设计者需要为它在整轮中的最高占用预留槽位。V3 的目标函数是各条 FIFO 峰值之和。在固定初态、逐分量最简次数以及原子顺序执行语义下比较所有合法的一周期顺序。

```bash
python3 -B rate.py optimize examples/batching.json --trace -o /tmp/batching-proof.json
python3 -B rate.py verify examples/batching.json /tmp/batching-proof.json --trace
python3 -B rate.py optimize examples/batching.json --budget 1
python3 -B evidence/storage_oracle.py
```

| 采集 → 分块 → 计量的 9 次执行 | 样本 FIFO 峰值 | 块 FIFO 峰值 | 专用槽位总数 |
|---|---:|---:|---:|
| 优先执行列表前端的 actor | 6 | 4 | 10 |
| 提前安排计量，让分块队列先腾空 | 4 | 2 | 6 |

本例最优顺序为 Capture、Capture、Block、Capture、Meter、Meter、Block、Meter、Meter，两条边都回到初态。查询检查了 28 个前缀，得到最优界 [6, 6]。原始证书和逐步占用见 [排程](evidence/batching.proof.json) 与 [终端结果](evidence/batching.txt)。只允许检查一个前缀时返回可行的 10 槽顺序，报告区间 [5, 10]。[限额试验](evidence/budget-one.txt)

分析器先保存可行的优先级排程作为上界，再在未完成的执行配额内按深度优先搜索合法顺序。每条边的峰值至少是初始令牌、单次生产量和单次消费量三者中的最大值。已经执行的前缀还提供了这条边目前实际到达的峰值。如果将这些逐边下界相加已经大于等于现有最优候选，就可排除该分支。找到更好的完整周期时替换候选。从同一执行次数状态出发的两条路径可能有不同的历史峰值，因此搜索保留各自的路径历史。

- `exact` 表示穷尽了每个可能改善结果的分支，或可行解达到了通用下界。
- `prefix_limit` 表示达到用户给定前缀预算。`--budget` 默认为 20,000，支持 1–100,000。仍可保存并回放当前最好顺序。
- `length_limit` 表示初始解与通用下界之间还有差距，且最简周期超过 64 步。程序返回这两个界和可行解，不展开搜索树。
- `no_period` 表示模型在指定初态无可优化周期，可查看普通分析器给出的矛盾闭环或阻塞前缀。基础模型的 20,000 步分析上限同样适用。

`-o` 的证书可独立验证顺序合法性和上界。重新运行 `optimize` 可以复算搜索边界和最优性。这里按等宽令牌计专用槽位；共享内存、不同字宽、时间限制、多周期优化以及边界宽度的收紧需要其他目标或算法。SDF³ 手册中的存储／吞吐设计空间分析可处理不同的问题范围。[SDF³ 分析手册](https://sstuijk.estue.nl/tools/sdf3/manuals/moc/sdf/analyze.html)

独立对照从六组已知次数向量构造 144 个三 actor 图，覆盖链、环、平行边和自环。参考程序按次数列出 10,224 个完整候选词，直接回放每个词的读前库存，保留 1,186 个合法顺序，取逐边峰值之和的最小值。38 个图阻塞，106 个图的精确值全部一致，其中 87 个优于优先级顺序。另用预算 1 和 4 得到 212 个区间，全部包含参考最优值。用例覆盖这批有限图，未测真实设备。[对照结果](evidence/storage-oracle.json)
