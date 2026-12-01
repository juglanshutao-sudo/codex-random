# Congestion Calendar · 有限资源项目排程

给计划员一组任务、先后关系、工期和每期资源容量，生成可重开的可行日程。规划时可以比较优先规则，逐步查看哪项任务被选中，找到工作台、人员等资源满载的连续时段。项目适合确定性工期、可再生资源的离线方案比较。示例及实验项目均为合成数据，时间单位由输入者统一约定。

**实验结论：假设在预设范围内被反驳。** 在 288 个留出项目中，拥塞切换相对训练中最佳固定规则平均缩短工期 0.446%，实例级 95% 区间为 [0.213%, 0.693%]。60 个项目变短，197 个持平，31 个变长。预设目标为至少 3%。计划员应比较同一项目的候选日程，不能从正的全体均值推断单个项目必然获益。

## 从两个工作台工位开始

在本目录运行。核心与复现实验仅用 Python 3.10+ 标准库，本批实测 CPython 3.12.14（Linux x86-64）。无需数据下载或服务。以下合成计量案例用两份台位容量和一名技术员完成准备、校准、计量与签核。

```sh
python3 -B cli.py plan examples/bench.json --rule tail --out /tmp/bench-plan.json
python3 -B cli.py check examples/bench.json /tmp/bench-plan.json
python3 -B cli.py exact examples/bench.json
```

前两条会显示同一份表。回读时重新累计逐时占用并核对每条依赖、完工期、下界与资源上限。

```text
makespan 8  |  lower bound 8  |  feasible
job                    start   end
calibrate                  0     3
prepare                    0     3
measure                    3     6
signoff                    6     8
resource               peak / cap    full-capacity intervals [start,end)
bench                    2 / 2      [0,6)
technician               1 / 1      [0,3) [6,8)
```

`examples/bench.json` 是可直接编辑的输入。每个 `id` 唯一，`after` 列出直接前驱，留空或省略表示无前驱。`duration` 和 `capacity` 为正整数。每项 `demand` 写全资源名，取非负整数且每维不超过容量。`[start,end)` 表示在 end 时刻释放，后继可立即开始。示例中 prepare 与 calibrate 可同时进行。tail 先安排第 3 期才能开始的 measure，再将 calibrate 插回第 0 期。

`--rule` 接受 `tail`、`successors`、`scarce`、`switch`、`random`。默认 switch 使用训练选出的阈值 4。`--threshold` 可改阈值，`--seed` 可复现随机规则或随机平局。输出 JSON 保存 `start`、`makespan`、按资源的逐期 `load`、每步 `decisions`（候选、瓶颈资源、需求比值、所用规则和起止时间）。输入错误时 CLI 返回状态 2，现有输出在验证成功后才替换。精确枚举面向不超过 14 个任务的小例；`--budget` 用已访问节点数限制工作量，`proven=false` 时只使用上下界。[已保存的示例日程](results/bench.plan.json)

## 可复现实验

```sh
python3 -B v0.py
python3 -B -m unittest -v
python3 -B experiment.py --out /tmp/congestion-replay
diff results/test.csv /tmp/congestion-replay/test.csv
diff results/summary.json /tmp/congestion-replay/summary.json
```

固定 144 个训练与 288 个独立留出项目，跨 24 个难度格。训练在三项固定公式和四项切换阈值内分别择优，得到 tail 与 4。主实验每个方法生成一次日程，另比较每个方法各排四次取最好。留出阶段的 5,760 份日程全部通过校验。16 个另设的八任务实例全部证明最优，其中 switch 在 14 个上取到最优，另外两个各晚一单位。此次单核运行约 6.8 秒、峰值约 15 MiB，机器负载会影响计时。[预设协议与三项文献参照](docs/protocol.md) · [训练选择](results/lock.json) · [小例精确结果](results/exact.csv)

| 优先规则 | 单次平均高于下界 | 四次取优平均高于下界 |
| --- | ---: | ---: |
| 最长剩余路径 tail | 19.19% | 17.90% |
| 可达后继数 successors | 21.07% | 18.74% |
| 短缺资源需求 scarce | 23.72% | 23.13% |
| 拥塞切换 switch | 18.62% | 17.95% |
| 随机排列 random | 29.13% | 23.86% |

上表以每个项目自己的下界为分母。下界没有证毕时，它与已知最优的差可能很大。四次取优的比较使用相同完整日程数。各次实测完工期、重启种子与 24 格各自的退化率均已保存。[单次与四次预算的逐实例结果](results/test.csv) · [所有留出观测](results/draws.csv) · [难度格](results/cells.csv)

**复盘一例退化。** 对 30 任务、3 类资源、稀疏网络、高需求的项目 201308，第二步时 18 项候选在资源 r3 上的需求为容量的 7.8 倍。tail 选 T09，switch 转用 scarce 选 T20。最终工期分别为 75 与 82。该比值把不同最早开工时刻的任务都计入候选，不能等同于同一时间发生实际超载。相反，在单资源的项目 200910，切换将 73 缩短到 66。这两个是按幅度事后选出的留出见证。

```sh
python3 -B generate.py 30 3 sparse heavy 201308 > /tmp/case-201308.json
python3 -B cli.py plan /tmp/case-201308.json --rule tail --out /tmp/case-tail.json
python3 -B cli.py plan /tmp/case-201308.json --rule switch --out /tmp/case-switch.json
```

## 实现与阶段证据

- `model.py` 验证输入，计算传递可达后继数、最长剩余路径及资源工时下界。`schedule.py` 选任务后试插入最早连续时隙，`audit` 用独立的起止差分重建负荷。整数逐时实现面向中小规模输入，内存随资源数和全部工期之和增长。
- `exact.py` 独立遍历拓扑优先序，用已排区间的开始/结束事件检验插入位置。任取一份最优日程，按其开工时间排序（正工期保证前驱严格在先）。依序左移时，在本任务原开工及其后的时段，之前各项都已在原日程开工，向左移动只会提前结束；原时段仍可用。故至少有一个枚举顺序不晚于最优日程。搜索只在最长剩余路径达不到更优上界时剪枝，预算耗尽会保留可行见证。
- V0 对四任务案例独立穷举全部至第 8 期的开工向量，发现唯一可行排期；串行生成器确实填回早期时隙。V1 增加验证、日程导出回读、多基线、留出与精确解实验。8 项回归覆盖多前驱、零需求、无效输入、篡改和独立开工穷举。数据覆盖范围仍限于这里的生成器。[V0 原始结果](results/v0.json) · [测试记录](results/tests.txt) · [训练原始数据](results/train.csv) · [精确解的可行开工见证](results/exact-witnesses.json)
- 负责人为本批 P02 开发者。源码、夹具及实验输出为本项目原创，使用 Python、命令行、Git 工作区与公开研究资料。不含第三方项目数据、论文图表或外部运行时。源码许可见 [LICENSE](LICENSE)。

### V2 · 整数边界上的决策

方法评审在容量 2⁵⁴ 的场景发现误判：需求总量比阈值少一单位，二进制浮点除法会将两者舍入相等。排程器现在以整数交叉相乘比较资源饱和度和阈值，并在每步记录需求总数及容量，读者可重建决定。两个独立边界场景已加入回归，9 项测试通过，重新生成的全部 8 个实验文件与 V1 逐字节一致。合成库以外的表现仍待检验。[测试记录](results/v2-tests.txt)

### V3 · 在有已知最优解的外部基准上复核

冻结现有策略后，将其用于 PSPLIB J30 全部 480 例，逐一核对公开的最优工期。单次比较只有 1 例改善，479 例持平；两种策略各有 246 例达到最优，平均差距分别为 4.9213%（固定）和 4.9115%（切换）。四次取优时两组各有 254 例达到最优。该基准上的收益比内部生成器更小。在最初 288 个留出项目中，以同样四次预算比较，切换平均收益也从 +0.4455% 变成 −0.0387%。稳定改进 3% 的预定目标仍未达到。[逐例结果](results/j30.csv) · [完整摘要](results/j30-summary.txt) · [外部验证协议](docs/external-protocol.md)

以下命令获取基准源文件，在新路径重建结果。工具校验两份输入的 SHA-256，并独立检查每份所排日程的容量、前驱及工期。原始实例与最优表从 PSPLIB 官方获取。[J30 官方入口](https://www.om-db.wi.tum.de/psplib/getdata.php?mode=sm)

```sh
curl -fL 'https://www.om-db.wi.tum.de/psplib/download_dataset.php?format=zip&mode=sm&set=j30' -o /tmp/j30.zip
curl -fL 'https://www.om-db.wi.tum.de/psplib/download_solution.php?mode=sm&set=j30&type=opt' -o /tmp/j30opt.txt
python3 -B psplib_j30.py /tmp/j30.zip /tmp/j30opt.txt /tmp/j30-reproduced.csv
cmp /tmp/j30-reproduced.csv results/j30.csv
```
