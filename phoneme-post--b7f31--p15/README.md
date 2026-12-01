# Phoneme Post

输入一张「拼写 → 音素」词表，训练一个可以逐片段检查的发音模型。研究者可以针对新词检查候选读音、拼写和音素的对应关系、其他读音还占多少模型概率，再用独立的有标注词表量化错误。附 1,600 个训练拼写、300 个留出拼写及可重训的权重。Python 3.10+ 标准库，实测 CPython 3.12.14/Linux。运行时离线，无 API 或按次成本。

## 试一个词

在本目录执行。查看第三个候选中的二字母片段，再对照它在模型中学到的全部输出。

```sh
python phoneme.py predict models/segment.json shred
python phoneme.py rules models/segment.json sh
python phoneme.py predict models/segment.json biskup pri žito --json
```

在所附模型中，`shred` 的第三个候选为 `SH R EH D`，对齐为 `sh→SH | r→R | e→EH | d→D`，模型给予 5.45% 概率。前两个候选分别以 `S HH` 起头，三者合计仅占 24.14%。这正是词典编辑需要回看读音的情形。未知字母单独列出，支持不同字母表需换相应的训练词表。

## 训练和复现

```sh
python phoneme.py train data/train.tsv my-model.json --skip-unalignable
python phoneme.py evaluate my-model.json data/heldout.tsv --single models/single.json --pairs my-pairs.jsonl
python verify.py
python verify.py --full
```

快速检查使用可枚举的小模型穷举每条路径，核对精确候选概率；完整检查还在临时目录从 TSV 重训两个模型、重做 300 个配对实验、比较权重、逐词结果和报告文件。完整实验无需上游词典或联网。

**替换语料**　UTF-8，每行一条，用一个 Tab 分隔拼写与空格分隔的音素。如 `ship<TAB>SH IH P`，其中 `<TAB>` 为实际制表符。同一拼写写在多行可保留多个读音，完全重复的行合并。一个词为 1–48 个字母，先 casefold，再 NFC 规范化；音素标签可以自定义。以 # 开头的行及空行跳过。训练的每一字母最多产生两个音素，默认对超限读音报告词名并退出；可显式选择跳过。评估会拒绝任何与模型训练输入重叠的拼写。训练与评估会在写入前核对输出路径和所有输入的文件身份，含符号链接及硬链接。保存时先完整写入同目录临时文件，再原子替换目的地。

**权重和对齐**　每一步消费 1–2 个字母并输出 0–2 个音素；可把无声片段显示为 ∅。用位置加权共现初始化词表的单调格，四轮 Viterbi 硬对齐与相对频率重估得到片段分布。较长拼写片段至少见于三种训练拼写。默认长度权重 0.78 和 0.22，可用 `--max-graph 1` 训练单字母消融。模型是普通 JSON，包含片段权重、各轮轨迹、输入摘要和防泄漏用的训练拼写列表。

给定拼写，一条路径的分数为所有步的「长度权重 × 片段发音条件概率」之积。先对所有完整路径求和得到分配函数，再为每个候选累加它的全部对齐路径；候选概率为两者的比值。显示其中分数最高的对齐。候选串来自宽度默认为 24 的束搜索，所以可能遗漏全局最优串；`other_mass` 是已展示串以外的精确模型质量。这个量没有经过真实世界正确率校准。报告未知字母时没有模型分布，JSON 用空列表和质量 1 表示未覆盖。长词与多音字会明显增加不确定性。

## 留出实验

1,722 条训练发音中，缩写 kwh 和 xml 的两个读音超出长度上限。实际学习使用 1,598 个拼写、1,720 条发音。独立留出的 300 词含 330 个发音，全部计入；每词可以匹配其中任一参考。完整选择规则、度量与事前可证伪条件见 [实验约定](PROTOCOL.md)。

| 模型 | 音素错误率 | 整词正确 | 前三命中 |
|---|---:|---:|---:|
| 可变长拼写片段 | 817 / 1,890 = 43.23% | 20 / 300 | 47 / 300 |
| 仅单字母 | 809 / 1,892 = 42.76% | 11 / 300 | 28 / 300 |

预测可匹配到不同长度的最邻近参考，表中音素分母因而略有差异。H1 在此语料划分的预定点估计上被反驳。差值 +0.47 个百分点，按词配对 2,000 次重采样的 95% 区间为 −1.47 至 +2.47 个百分点，证据也不足以判定总体方向。H2 在本划分获得支持，按最高候选概率等分后高分组 18/150 词正确，低分组 2/150。前三候选平均共覆盖 11.66% 模型质量。

**看反例**　`pri` 的最高候选 `P R IH` 概率达 40.54%，两种参考分别以 AY 和 IY 结尾。`burgeoning` 的最高候选距其参考 7 次编辑。制约因素包括上下文独立的片段发音、固定长度权重、较小且含专名的训练集。系统忽略重音，也没有句子上下文。完整正反例可在 [逐词配对结果](evidence/paired.jsonl) 中按词检索。[原始报告](evidence/summary.json) · [真实 CLI 示例](evidence/demo.txt)

**独立评审后的词长对照**　评审 A 指出词长可能解释概率排序。按最高概率从高到低的两组，平均字母数为 5.93、8.85；仅按拼写长度从短到长等分，平均长度为 5.75、9.03，已分别有 17/150、3/150 词正确。H2 只描述这个样本上的分组关系，数据无法确立置信度在词长之外的排查价值。此项为事后诊断，可用 `python length_check.py evidence/paired.jsonl` 独立重算。[诊断原始结果](evidence/length_check.json)

**窄束反例**　独立评审 C 在 `amey` 穷举出 2,084 种读音。用 `--beam 1 --top 1` 搜到 AE IY（5.08%），用默认宽度搜到 AH M IY（8.47%，穷举第一名）。若手头已有候选，可直接运行 `python phoneme.py align models/segment.json amey AH M IY`，输出精确路径总概率与最佳对齐，无需让束搜索先发现该候选。

## 保存人工订正并重训

以下演示以新目录保留原模型、训练集与留出结果。先从建议中选择读音，再键入列表之外的读音；两张 JSON 决策单保存模型身份、当时看到的候选与对齐、接受的读音、操作方式和备注。

```sh
mkdir my-review
python phoneme.py correct models/segment.json shred my-review/shred.json --candidate 3
python phoneme.py correct models/segment.json phoneme my-review/phoneme.json --phones 'F OW N IY M'
python phoneme.py apply models/segment.json data/train.tsv my-review/reviewed.tsv my-review/shred.json my-review/phoneme.json --heldout data/heldout.tsv
python phoneme.py train my-review/reviewed.tsv my-review/model.json --skip-unalignable
python phoneme.py align my-review/model.json phoneme F OW N IY M
python phoneme.py evaluate my-review/model.json data/heldout.tsv --pairs my-review/heldout.jsonl
```

默认 `--policy add` 可增加一个读音。若要更正词典中整个词的标签，使用 `--policy replace` 将其全部原有变体替换为接受的一个读音。`--note` 可记录依据。决策文件采用只创建语义；同名旧记录会保留。合并时重新计算候选、核对模型及语料摘要，拒绝已经换过模型的决定、同批同词的多个决定及受保护的留出词。手工输入仅由编辑者确认，文件可独立审阅。部署到新的学习轮次时先基于新模型观察并作出新决定。每轮继续保留原始训练资料。

在随附的两个**作者操作示例**中，训练输入由 1,600 词/1,722 条发音变成 1,602/1,724。重训前后 `shred` 已接受读音的精确模型概率从 5.4519% 变为 5.4554%，`phoneme` 从 0.1279% 变为 0.1299%。300 个保护词上的 PER 保持 817/1,890。本次演示检验决策持久化、重放和再评估，原预定消融结果仍以原模型为准。[两张可重放决定](examples/) · [模型与词表摘要、逐词前后对齐](evidence/correction_receipt.json) · [重训留出结果](evidence/reviewed_summary.json)

## 来源、参照与版本

[来源与许可](SOURCES.md) 列出抽样步骤、上游文件版本、阅读过的三个参照以及本项目与其能力差距。[轮次记录](STAGES.md) 记录验证与剩余问题。入口为 `phoneme.py`，学习与解码在 `engine.py`，成对评估在 `evaluation.py`，原始报告在 `evidence/`。批次 20261201-b7f31，P15，类别 E；项目负责人 /root/p15。
