# 盘点时隙 · Slot Census

一个阅读器知道每帧有几次碰撞，却看不到还剩多少个无源标签。下一帧应留多长？本项目用可重放的离线仿真比较四种决策，能追踪每一帧的观测、估计、真实剩余量以及预算消耗。适合研究随机接入或讲授碰撞协调的读者。项目号 20261201-7c41e938-P04，负责人 /root/p04。

## 运行

在本目录使用 Python 3.12 与 NumPy。运行环境为 Linux、Python 3.12.14、NumPy 2.3.5。输入无需网络或硬件。

```sh
python -m pip install -r requirements.txt
python slot_census.py trace --population 128 --seed 17 --method schoute
python slot_census.py trace --population 512 --method fixed --budget 128
python -m unittest -v
python slot_census.py experiment /tmp/slot-census-results
```

trace 的 JSON 中，before 和 remaining 是供研究者检查的真值。next_frame 来自读者可见的 length、empty、singles 和 collisions；明确标注的 oracle 则能读取真值。若下一整帧装不进预算，spent 保留实际消耗，cost 记完整预算。没有标签时仍消耗首帧才能报告完成；预算小于首帧时没有盘点结果。固定策略始终保留用户给出的首帧长度。Schoute 策略估计剩余量为 2.39 倍碰撞槽数，按绝对距离取最近的二次幂，等距取大者。vacancy 由空槽率逆推规模，退化范围内按代码列明的密集回退规则处理。oracle 按实际剩余数选择同样的离散帧长。

## 主实验与边界

对八种库存规模各取种子 0…127，全部策略使用相同初帧 32 和预算 4096 时隙。随机位由种子、轮号、标签 ID 定址，高位前缀决定槽号。策略分岔后，同轮的幸存标签仍共享同一组位。预定主检验要求 N=128 时 Schoute 完成率至少 95%，同时平均受限成本比固定策略低至少 20%。在本研究范围内，两项均获支持。

|标签数|固定策略平均成本|Schoute 平均成本|固定完成/128|Schoute 完成/128|
|---:|---:|---:|---:|---:|
|0|32.00|32.00|128|128|
|1|32.00|32.00|128|128|
|4|38.00|32.56|128|128|
|16|80.50|47.47|128|128|
|32|120.00|85.48|128|128|
|64|223.75|190.05|128|128|
|128|726.25|399.33|128|128|
|512|4096.00|1705.20|0|128|

主组节省 45.02%，按种子成对重采样 4000 次的百分位区间为 44.18% 至 45.86%。N=512 时固定方法平均剩余 511.98 个标签，其成本为预算截尾值。N≤1 的首帧已经足够，两种方法的成本完全相同。试验定义见[立项与参照](docs/design.md)，四策略的数值见[组别汇总](evidence/summary.json)、[全部 4096 次盘点记录](evidence/runs.csv)和[种子 17 的逐帧记录](evidence/traces.json)。

## 研究依据与实作范围

按 GS1 Gen2 附录 D 的空、单、多响应反馈构造观测接口，采用整帧决策；相对于标准协议，模型省略逐时隙调整和不同消息的发射时长。[GS1 Gen2](https://ref.gs1.org/standards/gen2/#page=185)

Barletta、Borgonovo 与 Filippini 对有限首帧下 Schoute 的渐近效率损失作了分析。这里提供小规模到严重过载的有限样本轨迹，保留超时；研究的时隙预算及定量结果只覆盖上述模拟条件。[渐近分析](https://jcoms.fesb.unist.hr/10.24138/jcomss.v12i1.93/) · [2.39 碰撞估计系数](https://www.mdpi.com/1424-8220/18/12/4426)

Barletta、Borgonovo 与 Cesana 的已知标签数分析启发了信息优势对照。我们的 oracle 也受离散帧长与相同首帧限制，其输出用于比较，没有求解预算约束下的全局最优控制。[已知标签数理论](https://arxiv.org/abs/1202.3914)

静态标签不增减、无丢包、无捕获效应；所有结论的单位是时隙。代码和模拟数据为本项目原创。实验依赖 NumPy（BSD-3-Clause），文献以链接引用。版本进展见[迭代记录](docs/iterations.md)。

## 反例与静态帧长的选择

种子配对能看见平均值隐去的代价。原实验 N=32 时 Schoute 相对固定 32 的胜/平/负为 120/5/3，N=64 为 124/0/4。运行下列两条命令可重放 N=64 最大的劣化见证。固定读者用了 192 时隙，反馈读者用了 220。汇总文件给出每组最大劣化的种子和实际成本，存在并列时取最小种子。

```sh
python slot_census.py trace --population 64 --seed 37 --method fixed
python slot_census.py trace --population 64 --seed 37 --method schoute
python sensitivity.py /tmp/slot-census-sensitivity
```

固定 32 可能让高密度标签盘点陷入过载。追加的探索性比较针对六种标签数，给静态方法每种规模独立选择一个帧长的优势。对双方先发同一 32 槽探测帧，静态方之后固定使用 4…512 八种二次幂之一。每个候选只看训练种子 2000…2031 的总受限成本，平手选小帧，随后在 0…127 的种子上出分。原实验的代码路径、统计定义与主门槛保留。附加比较在看到原实验结果后设计，结论仅供敏感性分析。

N=128 的静态帧选中 64。此时 Schoute 平均仍少 84.67 槽，成对百分位区间为少 78.89…90.78 槽；相对固定 32 的平均差曾是 326.92 槽。N=512 选 256 后平均差为 312.80 槽。另将 Schoute 非终止帧的剩余量估计减去帧后实际库存，按轮报告条件样本数、偏差与绝对误差。N=512 首帧平均低估 435.52 个标签，N=32 首帧平均低估 0.029 个。占满 32 个碰撞槽时该估计固定为 76.48，无法在单帧中分辨不同的高负载。

[训练帧长评分](evidence/fixed-training.csv) · [留出种子逐对数据](evidence/heldout-pairs.csv) · [逐轮估计误差](evidence/backlog-error.csv) · [敏感性汇总](evidence/sensitivity.json)

独立审查分别覆盖[问题与文献](reviews/p01.md)、[方法与实现](reviews/p02.md)、[复现与反例](reviews/p03.md)。

[独立评审与复验](reviews/README.md)
