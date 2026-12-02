# 岩相判读树 · Ice Core Log

在一口没有参加训练的井上，为什么 415.87 米的岩层被判为页岩？这个本地工具让层序标注研究者训练、剪枝并审查一棵分类树。每个预测都能追到测井值、缺测填补、分裂阈值和叶节点的训练样本。解释者可以用岩心或其他解释成果订正结果，导出时保留机器判读与修改理由。

## 用三条真实测井记录跑通判读

在本目录使用 Python 3.10+ 标准库。随附已训练的 JSON 模型、来自留出井 16/10-3 的三条记录和一项基于公开解释标签的示范订正。入口均可在本地离线运行。

```sh
python3 facies.py inspect evidence/force-run/model.json
python3 facies.py predict evidence/force-run/model.json examples/interval.csv > prediction.jsonl
python3 facies.py correct prediction.jsonl examples/corrections.csv > reviewed.jsonl
```

在 415.86959930 米，GR 为 93.37 gAPI，大于根节点阈值 43.78 gAPI。第二个节点需要 NPHI，此处缺测，使用训练井中位数 0.41267。最后一次 GR 判断进入 rootRRR，叶内 1,562 个训练点有 1,490 个被解释为页岩。输出为 Shale，公开人工标签为 Sandstone/Shale。示例订正保留原始分类、完整路径和模型指纹，同时写入 interpretation 和 review_note。训练占比反映该叶的样本组成，不能当作校准后的置信概率。[推断原始记录](evidence/predictions.jsonl) · [订正输出](evidence/reviewed.jsonl)

自己的测井 CSV 需要 Well Name、Depth，同一口井的深度具有唯一性。模型按列名读取 GR（gAPI）、RHOB（g/cm³）、NPHI（m³/m³）、DTC（µs/ft）及 RDEP（Ω·m），深度单位米。留空、NA、NaN、null、N/A 和整列未提供表示缺测。LAS 的专用缺值码需在导入前转换。某行所有训练有效的测井都缺失时输出 insufficient-logs，仍可由专家订正。预测忽略 Facies 列。每个 JSONL 对象保留原井深、模型文件 SHA-256 和逐次判断。多行订正文件需有 Well Name、Depth、Expected、Corrected、Reason、Model SHA256，使用同一批原始预测；预期标签或指纹不符、井深重复或未找到会返回 2 并解释原因。有效订正可填写专家使用的新类别。输出顺序与输入对应。

## 在自己的机器上重训与测量

```sh
python3 facies.py train data/force.csv --split data/split.json --out run
python3 facies.py predict run/model.json examples/interval.csv
python3 -B probe.py
python3 -B -m unittest -v
```

`--out` 取新目录，写入可独立重开的 model.json 和机器可读的 metrics.json。训练 CSV 比预测多一列 Facies。可用 `--features GR RHOB` 指定测井列，使用 `--depth`、`--min-leaf`改变生长参数。分井清单必须覆盖数据内每口井且互斥。井号会去首尾空格并忽略大小写，比对深度时把 1.0 与 1 视为相同位置。对同一论文实验应预先冻结分井与参数，逐行随机留出会让相邻层段出现在两侧。[实验协议](PROTOCOL.md) · [井名清单](data/split.json) · [来源、许可及原始转换脚本](data/NOTICE.md)

模型在六口训练井中搜索降低 Gini 不纯度的数值阈值，每种可能分切至少留下十个样本，深度至多八层。每次分裂独立计数各类，等票取字典序靠前的标签。仅用这些井估计各列中位数，训练阶段全缺的特征不参与分切。两个验证井供自底向上的减错剪枝使用。子树预测与其根节点多数类对验证记录同样准确时选择叶；若零条验证记录经过，也收缩该子树。每个候选节点的到达记录数、两种方案的错误数与决定都保存在 pruning 数组。冻结模型后再测另外两口井。

| 留出测试井的 919 个采样点 | 命中数 | 准确率 | 宏 F1 |
|---|---:|---:|---:|
| 训练多数类 Shale | 576 | 62.68% | 0.1101 |
| 生长树，108 叶 | 627 | 68.23% | 0.2217 |
| 验证井剪枝，21 叶 | 629 | 68.44% | 0.2238 |

样本来自挪威海域 FORCE 实测资料，经确定性抽样共 6,305 个深度点。训练 4,413 个，验证 973 个。剪枝使验证命中从 687 增至 750，测试命中只提高两个。与多数类相比，16/10-2 从 19/121 升至 70/121，16/10-3 从 557/798 升至 559/798。受井长及类别不均衡影响，总准确率遮住了少数类的错误。34 个 Chalk 和 12 个 Tuff 全部漏判，78 个 Limestone 只判对 1 个。单次两井留出只描述此次试验。训练、验证和测试配方、本次原始混淆计数（行真、列预测）、逐井逐类结果可独立重算。[实验输出](evidence/force-run/metrics.json) · [已保存模型](evidence/force-run/model.json) · [终端输出](evidence/v1-run.txt)

## 需求、参照和验收

- FORCE 官方任务将深度点的测井数值映射到地质专家解释的分类，并明确测试井会缺失部分曲线。参阅赛事的输入、标签、缺失字段和盲井设置，选用公开解释和真实缺测来检验流程。赛事采用专门的成本矩阵并另设盲井，此处报告自己的分组和直接命中率。[原任务](https://thinkonward.com/app/c/challenges/force-well-logs/overview) · [原始数据](https://doi.org/10.5281/zenodo.4351156)
- Roberts 等论证分块验证可减少相邻观测相关带来的乐观估计，同时提醒整块留出可能引入外推。阅读其分组逻辑，本工具固定整井边界，并公开逐井差异；未测量井间距离或对其他盆地的迁移性能。[Roberts et al., 2017](https://doi.org/10.1111/ecog.02881)
- scikit-learn 的决策路径示例展示如何定位叶节点、提取每次阈值判断并与特征值比对。阅读该例和剪枝说明后，本工具加入每步的原始值、填补值及人工订正。实际计算使用本地实现的 Gini 搜索和验证井减错剪枝。scikit-learn 还提供代价复杂度剪枝路径。[决策路径示例](https://scikit-learn.org/stable/auto_examples/tree/plot_unveil_tree_structure.html) · [最小代价复杂度剪枝](https://scikit-learn.org/stable/modules/tree.html#minimal-cost-complexity-pruning)

负责人 P16，批次 20261202-ef739a，目录 ice-core-log--ef739a--p16。V0 的独立探针在预设反例上判断过拟合分裂是否被验证井删去。V1 的验收包含模型保存重开、未见井推断、含缺测的解释、专家纠正、损坏输入、训练隔离和真实留井报告。回归测试还替换全部测试井数值与标签并逐字节比对训练模型。实验只依赖 Python 标准库，本次实测版本为 CPython 3.12.14。[探针](probe.py) · [V0 实测](evidence/v0.txt) · [测试](test_facies.py) · [运行记录](evidence/v1-tests.txt)

## 独立审查修正与十井逐井检验

P05 的复测用训练参数 RH0B（数字零）触发了列名拼写问题。V1 会当作整列缺值继续训练，叶数从 21 变为 25。V2 要求训练文件具备每个指定列名，复测用例退出 2 且没有写入模型。已提供但全部留空的训练列会记录为空中位数；推断井可以从头缺失某一测井列。[独立复核记录](../_lab/batches/20261202-ef739a/reviews/P16/p05.md) · [修正测试](evidence/v2-tests.txt)

原留井试验中，多数增益来自较短的 16/10-2。为观察结果对井的依赖，V3 增加独立的逐井检验入口。按井号排序依次留一口作外层测试，后两口作内层剪枝，其余七口重新训练。先固定顺序和模型参数，各井恰好被预测一次。输出各轮三组井名、中位数、剪枝前后叶数、两种分类器的原始混淆计数及额外命中数。需要至少四口有标签的井。

```sh
python3 facies.py crosscheck data/force.csv > crosscheck.json
```

![每口留出井的原始多数类与剪枝树准确率，右侧给出采样点数](evidence/well-accuracy.png)

十口井等权时，剪枝树和训练多数类的平均准确率分别为 71.16% 和 57.42%。按所有深度点合并，命中分别为 4,696/6,305 和 3,823/6,305，宏 F1 分别为 0.2451 和 0.0755。十口井均有额外命中，但对 16/1-6 A 仅多判对 3/181，且 16/10-2 的树准确率只有 41.32%。不同折保留 3 至 38 个叶节点，井的选择确实会影响剪枝强度。各折共享大量训练数据，样本取自同一发布资料，不能据此给出跨盆地保证。该补充试验没有用于调参或替换已发布模型。[冻结规则](PROTOCOL.md) · [十井原始计数](evidence/crosscheck.json) · [制图脚本，需 matplotlib](evidence/plot_wells.py) · [最终回归](evidence/v3-tests.txt)
