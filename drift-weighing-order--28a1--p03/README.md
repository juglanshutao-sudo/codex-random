# 两件量块先量哪一件

**八次读数，二次漂移。** 等间隔执行 `A B B A B A A B`，两件各量四次。A 在 0、3、5、6 时刻的平方和为 70，B 在 1、2、4、7 时刻也是 70。若重复做两遍 ABBA，平方和变成 74 与 66，每单位二次项带来 (74−66)/4 = 2 的偏差。先确定仪器实际记录的时刻，再判断这种抵消是否成立。

本项目是确定性数值实验。输入长度、漂移系数、计划和仿实际时刻均为合成样本。输出保留分数，可沿每条合成读数复算。运行需 Python 3.10+ 标准库，目录可独立复制。

## 做一组测量

```bash
python3 -B weigh.py examples/eight.json
python3 -B weigh.py examples/late.json
python3 -B weigh.py examples/timestamps.json
```

从 `examples/eight.json` 复制一份。设定块阶 `m`（2～6），每组共 2^m 次，A 和 B 各半。`scheme` 可取 `ptm`、`ab`、`abba` 或完整排程字符串。从常数项到高阶项给出 `coefficients`，如 `[0,0,"1/8"]` 代表 t²/8。A、B 是两块在相同长度单位下的设定真值，省略时均取 0。整数、小数或引号内分数均可。

不填时刻即以 0、1、2… 为计划，每个单位代表一个标称间隔。`a_delay` 是**每次读 A 的固定偏时**，取 0≤δ<1；B 的时刻不动，延迟不累计。要检查现场记录，将严格递增的相对时间依次填入 `times` 并去掉 `a_delay`。各项系数须采用与这些时刻一致的时间单位与时间原点。

读输出时，`order` 是完整操作排程，`readings` 逐次给出零起算的序号、量块、实际时刻及仿真读数。`moments` 中的 `raw_difference` 是 A 与 B 的幂和之差，除以任一组的读数数目得到 `mean_difference`，再乘以该阶系数得到 `bias_term`。`first_nonzero` 是从低阶起首次无法抵消的单项式次数；若为空，只表明截至 `tested_through` 未发现反例。`observed_bias` 从合成读数均值之差扣除真 A−B，`predicted_bias` 加总各阶矩贡献。输入无效退出 2，证书不相等退出 1。

## 挑选下一组排程

若实际时刻可按均匀间隔控制，为抵消至 r 次的多项式漂移，选用 m≥r+1 的 PTM 块，取支持范围内最小可用 m 可减少测量次数。运行后按 `order` 执行，以实录时刻再验。八步例 `late.json` 的斜率为 −3/4、A 固定晚 1/4 间隔，哪怕取 m=6，残余仍是 −3/16。可按已知 A 偏时提前触发，随后用实测时刻核对。随机噪声、热瞬态、慢变非多项式漂移、控制块校准与完整不确定度预算均超出本实验。

| 八次采样，单位单项式 | 交替 AB | 两遍 ABBA | PTM 八步 |
|---|---:|---:|---:|
| 等距，一次 | −1 | 0 | 0 |
| 等距，二次 | −7 | 2 | 0 |
| 等距，三次 | −52 | 21 | −12 |
| A 晚 1/4，一次 | −3/4 | 1/4 | 1/4 |

### 把换件偏时和容差纳入选择

如果仅从 B 切换到 A 时才晚读，初始 A 与连续的 A 都按时，使用显式时间戳。八步排程中晚读的只有第 4、6 次。斜率为 1、偏时为 1/4 时，A 的四次读数平均偏晚 1/8。每次 A 都晚 1/4 的模型则得到 1/4。现场若一次换件延迟还推迟后续各读数，请直接回放整串实际时间戳。[仅在换件时晚读的输入](examples/transition.json) · [逐笔输出](evidence/v2/transition.json)

已知每次 A 都晚 d、漂移至多二次，并且名义起点为零时，运行下列命令比较 8、16、32、64 步。输入的时间单位须与 c₁、c₂ 相配。工具用绝对偏差与含端点的容限比较，输出首个合格的最短排程及逐步时刻。如无合格方案，结果为 `null`。若 d 大到造成非递增时刻，各候选会显示原因。

```bash
python3 -B budget.py examples/fixed-step.json
python3 -B budget.py examples/fixed-duration.json
```

固定步距 h、N=2^m、m≥3 时，D₂=d(N−1)h+d²。每步相隔一个时间单位、所有 A 均晚 1/4、漂移为 t² 时，四种长度的偏差分别是 29/16、61/16、125/16、253/16。八步已消去等距下的二次项；继续加长块，会加大这一偏时造成的二次残差。[逐阶对照](evidence/v3/arrival.csv)

`fixed-step.json` 的漂移为 −3t/5+t²/8，d=1/8、容限为 1/8。每步相隔 1 时，八步偏差 93/2560，十六步已达 413/2560，只有八步合格。若工作台要求**首条到末条实际读数恰为 14 个时间单位**，改用 `duration`；保持漂移系数与物理偏时相同，四种长度均超出该容限。两种示例都以首个 A 的名义时刻为 0，首个实际时刻为 d。[固定步距结果](evidence/v3/fixed-step.json) · [固定实际时长结果](evidence/v3/fixed-duration.json)

## 复现实验

```bash
python3 -B experiments/v0.py
python3 -B experiments/sweep.py
python3 -B -m unittest -v
```

[原始风险试验](evidence/v0/result.csv) 给出四组手算判据；[逐项注入记录](evidence/v1/sweep.csv) 给出 150 组结果，其中每个阶数都包含超过预期消除阶的首个单项式。示例的逐笔输出见 [等距](evidence/v1/eight.json)、[固定偏时](evidence/v1/late.json)、[非均匀时刻](evidence/v1/timestamps.json)。另见 [参照与方法](METHOD.md)、[阶段记录](HISTORY.md) 及 [独立评审状态](REVIEW.md)。

精确导出保留整数或 `分子/分母` 的 JSON 字符串；在本批 CPython 3.12 上，两端均有 4321 位的分数也可完整写出。输出规模随输入增长，探针在临时目录重建并逐位校核，不需保存几兆字节的演示文件。输入整数的解析仍遵循本机解释器的十进制输入限制，无法解析时返回 2。[大数探针记录](evidence/v2/export.txt)

```bash
python3 -B experiments/export_probe.py
python3 -B experiments/arrival.py
```
