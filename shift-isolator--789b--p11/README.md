# Shift Isolator · 液压循环异常复核

工况分析员可以用已知泵无内泄漏的循环建立参照，给后续循环排序，比较两个读数经过的每条分裂路径，并把复核结果交给下一班。项目随附液压试验台的实测派生数据、可重开的模型、完整留出队列及带一次示例复核的交接表。负责人为 `/root/p11`，登记号为 `20261201-789b5e3a-P11`。

**先看一次误报。** 第 1783 周期与其他八个周期并列最高分，原始试验记录却显示泵无内泄漏。将它和第 1428 周期对照，在第 0 棵树的节点 14，两者的流量极差分别为 19.306 和 20.479 L/min，落在阈值 19.5264 两侧。前者 4 步到单样本叶，后者 6 步到达含 15 个训练点的叶，修正后长度为 10.5659。整片森林分别给出 0.67405 和 0.53428。值班人员可以根据试验记录标记为已解释，并留下理由。[路径原始数据](evidence/v1/path.json) · [交接 CSV](evidence/v1/reviewed.csv)

## 使用

Linux 上使用 Python 3.12 和 scikit-learn 1.8.0 完成实测。训练和完整验证需要安装 `requirements.txt` 的依赖。已有的模型打分、路径比较、复核和导出仅用 Python 标准库。运行过程完全在本地进行，无账号、上传、API 密钥及按次费用。

```sh
bash verify.sh
mkdir -p work
python shift.py fit data/cycles.csv work/model.json --train-end 1100 --cal-end 1400
python shift.py score work/model.json data/cycles.csv work/queue.json --select-future
python shift.py compare work/model.json work/queue.json 1783 1428 work/paths.json --tree 0
python shift.py review work/queue.json work/reviews.sqlite 1783 investigate '核对泵内泄漏记录'
python shift.py review work/queue.json work/reviews.sqlite 1783 expected '原始标签为无内泄漏；冷却效率为100%，阀状态为90%'
python shift.py export work/queue.json work/handoff.csv --database work/reviews.sqlite
python shift.py evaluate work/queue.json work/evaluation.json
```

- 自有 CSV 每行一个周期，`cycle` 为严格递增正整数，`label` 可取 0（参照工况）、1（目标异常），预测时可留空或省略。以 `--features pressure,flow,temp` 指定有序、有限数值特征。合并表用 `--select-future`，独立未来表直接打分。训练支持自定种子、树数、采样数及校准分位点。完整参数见 `python shift.py fit -h`。
- 队列保留每个输入向量、真实标签（若有）、双模型分数、告警结果、模型指纹及读数指纹。分数从高到低，同分以周期号递增。删除 `--tree 0` 即导出所有树的阈值、两侧比较、首处分叉、叶样本数、修正长度和差。分裂判断使用 float32 输入与双精度阈值。
- `review` 追加决定，状态取 `investigate`（待核查）、`expected`（已解释）、`confirmed`（已确认异常）。多次复核保留在 SQLite 的 decisions 表；CSV 取同一模型、周期和传感器向量的最新决定。修改反馈不会改变标签、模型或评估数。新班次用同一数据库导出即可继续交接。随附的两步示例由作者按原始标签演示，尚未经过真实运维人员复核。

## 实测工况与时间边界

UCI 作者在真实液压试验台上改变四项部件条件，记录每个 60 秒循环的多个传感器读数。这里专门评估**泵内泄漏**，标签来自 profile.txt 第三列。弱泄漏或强泄漏记为 1，无泄漏记为 0。2,205 个周期中有 1,449 个由发布者标注为稳定。派生表保留这些周期的原编号和次序。稳定且四项部件均最优的周期只有 10 个，因此本工具仅把泵无泄漏定义为参照，其他部件的状态单列供复核。[数据、许可与复算](data/SOURCES.md)

| 用途 | 原始周期范围 | 进入该阶段的样本 |
|---|---:|---:|
| 建林与估计边际尺度 | 1–1100 | 200 个稳定、泵无泄漏的周期 |
| 固定两种告警阈值 | 1101–1400 | 80 个稳定、泵无泄漏的周期 |
| 评分与评估 | 1401–2205 | 全部 552 个稳定周期，其中 343 个存在泄漏 |

建林时 48 棵树各无放回取 64 个样本，种子 73。树的特征只有 7 个传感器汇总量。两种阈值都取校准分数按升序的第 ⌈0.95n⌉ 项，严格大于阈值触发。MAD 基线取各列相对训练中位数的最大标准化绝对偏差，尺度为 1.4826×MAD。MAD 为零时依次使用 IQR/1.349、训练极差；整列恒定时忽略并记录。实际流量极差列使用 IQR 后备。森林分数为 2 的负归一化平均路径长度次幂，沿用 scikit-learn 叶内对数近似，较大分数表示较短隔离路径。

| 留出结果 | 阈值 | 检出 | 漏报 | 误报 | 真阴性 |
|---|---:|---:|---:|---:|---:|
| Isolation Forest | 0.597328 | 317 | 26 | 170 | 39 |
| 边际 MAD | 7.452709 | 343 | 0 | 170 | 39 |

在冷却效率 100% 的留出组，森林对 169 个无泄漏周期中的 166 个告警。在仍为 20% 的组中，同项计数为 4/40。固定阈值随工况切换出现大量误报，本次结果不足以单凭异常分决定维修，也没有表明森林胜过 MAD。试验为单台架连续周期，重复运行与相邻周期相关，不能推断其他设备的独立故障率。[分组原始计数](evidence/v1/evaluation.json)

## 参照与验收

1. scikit-learn 给出随机轴向分裂、深度限制和叶内补偿。这里用其原生训练器建林，另用标准库解释 JSON 模型。对 552 个留出分数逐项对齐 `-score_samples`，最大绝对误差为 2.23×10⁻¹⁶ 以下，同时核对 26,496 个原生叶号。当前格式覆盖此轴向、全特征、无放回实现。[算法 API](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html)
2. H2O-3 提供异常解释教程、污染比例设置和验证数据接口。本作把正常样本的时间后段留给阈值，用逐树分叉解释单条队列记录。双案例的路径差能定位模型做决定之处，真实泄漏类型和严重程度仍需试验标签或检修资料。分布式建模未在本工具中测量。[H2O-3 Isolation Forest](https://docs.h2o.ai/h2o/latest-stable/h2o-docs/data-science/if.html)
3. isotree 支持扩展隔离森林、模型导出及多种预测接口。本作交付可直接审阅的轴向树及反馈指纹，核查重点是复开同一份模型后的路径一致性，未做扩展超平面、缺失值路由或跨库模型导入。[isotree API](https://isotree.readthedocs.io/en/latest/)

`verify.sh` 从派生表重新训练、重开 JSON、逐树核对、比较删除未来数据后的模型，运行误报演示、复开交接表，并覆盖无标签、重用周期号、错误时间顺序、非法浮点值、模型损坏和无效树号。演示、验证和代码指纹见 [验证记录](evidence/v1/verification.json) 与 [迭代记录](evidence/iterations.md)。`prepare.py` 是公开原始包的独立复算入口。运行代码采用 [MIT 许可](LICENSE)，派生数据另遵循原作者 CC BY 4.0。

## 按工况判断现有参照是否合适

```sh
python shift.py regimes evidence/v1/model.json data/cycles.csv evidence/v1/queue.json work/support.json --group cooler --cycle 1783
```

`regimes` 报告每种工况在正常训练、正常校准和所提交队列中的周期数和误报数。coverage 同时列出源表的全部期外周期数、队列周期数和覆盖是否完整。读取冻结模型的训练与校准特征指纹，并按周期核对队列读数、标签及工况。可以从 `cooler`、`valve`、`accumulator` 选择一种试验条件。工具优先在相同工况的正常校准周期中寻找最接近的向量，使用训练期鲁棒列尺度计算均方根距离，恒定列不参与，距离相同时取较早周期。若该工况此前未校准，报告显式标记跨工况对照，并保留该队列的样本及告警。

| 待复核周期 | 冷却效率 | 同工况校准样本 | 最近正常参照 | 标准化距离 | 路径较短／相同／较长 |
|---:|---:|---:|---:|---:|---:|
| 1783 | 100% | 0 | 1320，冷却效率 20% | 2.7660 | 16／31／1 |
| 1428 | 20% | 80 | 1299，冷却效率 20% | 0.2768 | 11／31／6 |

冷却效率 100% 的 489 个留出周期，在训练和校准阶段都没有同工况正常参照。该组 476 个森林告警中有 166 个试验标签为无泄漏。效率 20% 的 63 个留出周期有 80 个同工况校准参照，11 个森林告警中有 4 个无泄漏。报告还列出绝对路径长度差最大的树及两条完整判断路径。这些数字帮助复核人员查找适宜参照，没有调整分类阈值。冷却效率取实验者设置的 profile 字段，现场使用这项分析需要独立取得相应工况。训练时只冻结数值向量和周期；本次使用的工况列通过报告中的条件摘要指纹记录，历史工况的准确性仍取决于数据来源。[1783 的完整路径对照](evidence/v3/cooler-1783.json) · [1428 的同工况对照](evidence/v3/cooler-1428.json)

写入命令会在开始前核对输入和输出指向的文件，包括符号链接、硬链接及 SQLite 的日志、WAL 和共享内存文件。已有独立输出仍可刷新。若自定义传感器与 CSV 交接字段重名，导出的所有传感器列统一加 `sensor.` 前缀。例如输入含 `iso_score` 与 `sensor.iso_score`，它们就分别位于 `sensor.iso_score` 与 `sensor.sensor.iso_score`，模型分数仍在 `iso_score`。旧冻结模型和队列可直接重新导出。[修订复验](evidence/v3/verification.json)

[查看独立审查、修订和复验记录](REVIEW.md)
