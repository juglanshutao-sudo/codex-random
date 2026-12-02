# Word Pair Atelier · 双语词对齐工作台

给出一份已经按句对齐的双语文本，训练两个小型词汇模型，再检查一句新译文中哪些词互相对应。每条建议都能追到两侧位置的后验概率。复核者可以保存另一组词边，重新打开原句，导出最后采用的版本。

例如 `open the blue window` 和 `ouvre la fenêtre bleue`。模型把 blue 连到 bleue、window 连到 fenêtre，却漏掉了 the 与 la。输入正好包含两种容易被连线遮住的信息：英文形容词与法文名词次序互换，且当前训练语料对冠词的证据不足。

## 五分钟跑一遍

在本项目目录运行。Python 3.12 已实测，使用标准库和 SQLite。训练、查询和修订均可离线运行，无需账号、服务或权重下载。以下命令在新的临时目录中留下独立模型及修订库。

```bash
run_dir=$(mktemp -d)
python3 atelier.py train data/train.tsv "$run_dir/model.json" --iterations 12
python3 atelier.py align "$run_dir/model.json" 'open the blue window' 'ouvre la fenêtre bleue'
python3 atelier.py lexicon "$run_dir/model.json" blue
python3 atelier.py revise "$run_dir/model.json" 'open the blue window' 'ouvre la fenêtre bleue' \
  --reviews "$run_dir/reviews.sqlite" --base 0 --edges '0-0 1-1 2-3 3-2' --note '复核本句冠词 the 与 la。'
python3 atelier.py align "$run_dir/model.json" 'open the blue window' 'ouvre la fenêtre bleue' \
  --reviews "$run_dir/reviews.sqlite" --format pharaoh
python3 atelier.py score "$run_dir/model.json" data/heldout.tsv
python3 -B -m unittest discover -s tests -v
```

第一次查看的交集是 `0-0 2-3 3-2`。最后一次查看采用第 1 次修订，输出 `0-0 1-1 2-3 3-2`。用默认文本格式重开可以看到完整修订历史，用 `--format json` 可以取回每个位置的全量后验、单向边、原始交集和实际采用的边。已有可直接重载的 [示例模型](evidence/demo-model.json) 及含过期写入案例的 [实际命令记录](evidence/review-session.txt)。

## 输入与坐标

- 训练 TSV 每行恰好两列：源句、目标句。金标 TSV 另有第三列零起点的 `源位置-目标位置` 对，空第三列表示金标无边。文件使用 UTF-8，字段以制表符分隔，无表头。句子本身必须有词。
- 每个词以空白分隔。工具保留大小写、重音和标点，并统一 Unicode NFC。请对训练及实际句子采用同一套分词；中文等语言需要预先分词。把整段未分句的译文送入会使共现范围失真。
- 重复词按位置计算。例如 `window window` 是两个候选位置。NULL 位于后验数组下标 0，真实位置 i 的概率位于数组下标 i+1，导出的词边只用真实位置。
- 从指定模型路径加载词表、条件概率、各轮似然及训练句对指纹。训练输出要求一个新路径。修订以模型内容指纹和规范化后的整句对绑定。含其它表的 SQLite 文件会被拒绝。

## 依据及适用工作流

平行语料的单词对应关系用于双语词典研究和机器翻译。Moses 的实际训练文档展示了形成双向交集、基于邻接扩边及检查动词错配的过程。这里把“打开出错句、追查两侧依据、留下人工词边”做成离线 CLI。将其用于小规模课程语料或试标集，是本项目的使用假设，尚未有外部标注团队试用数据。[Brown 等原文](https://aclanthology.org/J93-2003/) · [Moses 训练流程](https://www2.statmt.org/moses/?n=FactoredTraining.AlignWords)

2026-12-01 UTC 实读以下资料。代码独立实现，示例语料为本项目原创。

| 查看位置及方式 | 对本工具的具体影响 | 参照覆盖而本工具未覆盖的部分 |
|---|---|---|
| [Brown、Della Pietra、Della Pietra、Mercer 1993](https://aclanthology.org/J93-2003.pdf)，在线 PDF §4.1、4.2，核读位置先验及后验公式 | 把 NULL 与所有源位置放进同个分母，逐轮估计词汇条件概率 | 论文还处理位置、生成词数及大规模议会语料 |
| [NLTK 的 IBMModel1 源码](https://www.nltk.org/_modules/nltk/translate/ibm1.html)，在线源码的初始化、train 和 align 入口 | 对照 E 步软计数及 M 步按条件词归一，明确输出坐标与训练方向的关系 | 本例专用 JSON 格式，未实现 NLTK 的 AlignedSent 对象体系 |
| [fast_align](https://github.com/clab/fast_align#output)，在线 README 的输入、正反向运行和输出段 | 使用零起点 Pharaoh 词边，便于将复核结果交给已有流程 | fast_align 的模型含对角位置偏好和高性能 C++ 实现 |
| [Moses Align Words](https://www2.statmt.org/moses/?n=FactoredTraining.AlignWords)，在线读双向交集、扩边伪代码和动词错配实例 | 同屏给出交集与仅单向存在的边，让复核者决定如何补回 | V1 在交集后交由复核者判断，未自动 grow-diag-final 或提取短语表 |

## 模型、提示和主要难点

对每个目标词位置 j，IBM Model 1 从源侧的 NULL 和各真实位置等概率选择一个位置 i，再使用词汇条件概率 t(目标词 | 源词) 生成该词。句内的后验是该位置的 t 除以所有候选位置的 t 之和。EM 从全目标词汇均匀初始化，按位置累积后验，再按源词归一化。交换语言方向重新估计独立参数，反向坐标翻回源-目标顺序，然后取两组边的交集。没有位置或词长先验参与解码。

1. **可辨识性与空对齐。** 40 个训练句都恰有一个 the，源侧的 the 与每句必含的 NULL 始终共现。训练后它们的条件概率行相同，增加迭代数无法提供区分两者的证据。具体句中需要人工判断冠词，有同样问题的高频功能词值得优先查看。
2. **重复位置与方向差异。** 同一个词出现在两个位置会瓜分后验质量。把计数写成词集合或直接选第一个最大值会掩盖这类歧义。两个方向也可能选择不同词边，故同时保留单向集合、分歧和交集。
3. **复核可追溯性。** `revise` 接受完整替换边集，可以一对多、多对一或用空字符串清空。每次写入都在事务内校验 `--base`，并追加版本、理由和 UTC 时间；旧终端写入过期版本会得到当前版本号。新的进程使用同一修订库即可重开。若要撤回，依据最新版本再次提交先前的完整边集。评测始终使用模型自动输出。

| 状态 | 如何解读 |
|---|---|
| linked | 有唯一最大候选，第一与第二概率差至少 0.15 |
| close | 最大候选为真实位置且领先幅度小于 0.15，仍保留该方向候选，宜复核 |
| tie | 最高候选在浮点容差内相等，该方向暂不连边；完整 JSON 含所有并列位置 |
| null | NULL 独占最大值，该词在此方向无真实词边 |
| oov / no-evidence | 目标侧词表未收录该词，或本句所有候选权重总和为零；后验留空 |

0.15 是阅读提示阈值，尚未校准为真实正确率。文本视图显示前 3 个位置并四舍五入至三位，可在 JSON 中看到原始值。lexicon 查询的是训练得到的整行条件概率，同一个词在具体句中的后验还取决于其它候选位置。训练量随轮数和所有句对的源、目标长度乘积增长，面向小语料。

## 数据及验收

[训练集](data/train.tsv) 含 40 对原创英法指令句。[留出集](data/heldout.tsv) 含 10 对另写的词语重组、40 条依据句义指定的金标边。训练入口严格要求双列，只从训练文件学习词表。评分在另一个进程读取保存的参数，并逐句核对训练指纹以拒绝完全相同的规范化句对。样例有意共享主题、词汇与句法模板；指纹检查仅发现完全相同的句对。十句都来自同一构造来源，未测跨领域、长句或独立标注者间一致性。

| 固定 12 轮，无人工修订 | 命中/预测/金标 | 微平均精确率 | 召回率 | F1 |
|---|---:|---:|---:|---:|
| 正向 | 30/30/40 | 1.000 | 0.750 | 0.857 |
| 反向 | 30/30/40 | 1.000 | 0.750 | 0.857 |
| 双向交集 | 30/30/40 | 1.000 | 0.750 | 0.857 |
| 同序基线（位置 i 连位置 i） | 22/40/40 | 0.550 | 0.550 | 0.550 |

交集漏掉 10 个冠词边，没有多余边；在本样例里两个方向的硬边完全相同。可从 [逐句差异及计数](evidence/heldout-score.json) 重新计算。若某项指标分母为零，报告使用 JSON null。

| 阶段 | 目标、实测及剩余 |
|---|---|
| V0 | 检查最大风险：重复位置、NULL 与未知目标词。在 40 对真实输入上运行正反向 12 轮 EM。压力句的两个 window 对 fenêtre 各取得约 0.499999，未知 inconnue 没有后验，交集只保留 open–ouvre。见 [原始概率](evidence/v0.json)。该阶段仅验证估计器。 |
| V1 | 增加 CLI、模型保存和校验、独立加载、修订历史和留出评分。两侧训练对数似然分别由 −485.456、−473.530 升至 −243.217、−212.360。用穷举潜在对齐的短句核算似然，另测非对称坐标、未知词、过期写入、模型覆盖保护及训练/留出重合拒绝。见 [训练轨迹](evidence/training.json)、[验收用例](tests/test_atelier.py)。主要残余是短模板语料、词序建模缺失和候选精度未校准。 |

## V2 · 训练记录复核

独立审查 P11-1 发现，把模型的训练指纹清单替换为单个 64 字符的 `zz…zz` 后，V1 仍接受它，甚至为原训练句给出分数。V2 载入时核验小写十六进制、指纹唯一性、去重指纹数不超过训练行数、EM 轮数以及每方向的有限似然记录长度（初值加每轮一个值）。重复训练行可以合法地贡献多个样本、一个指纹。已有模型可以直接打开。

```bash
python3 atelier.py score evidence/demo-model.json data/heldout.tsv --check-train data/train.tsv
```

有原训练 TSV 时，`--check-train` 重新计算规范化句对的全部指纹，并核对总行数。仅靠模型自述无法发现格式正确的替换指纹。即使有 TSV，上述核对也只证明去重集合和行数一致；行顺序、相同总数下重复句的频数分配，以及模型训练者的身份均不在验证范围。实测原模型拒绝重合句，畸形指纹、错误计数、轨迹长度冲突和与给定语料不符的合法指纹均在评分前报错。原始留出 JSON 逐项相同。见 [CLI 复验记录](evidence/v2-verification.json) 和 [元信息回归](tests/test_metadata.py)。

## V3 · 比较自动扩边

先用默认交集查看高一致性的词边，再用 `--sym grow-diag-final` 看单向候选能补回哪些位置。它从交集出发，在并集的八邻域内反复加入至少有一端尚未连线的边；停止生长后，再按正向、反向各扫一次，补入至少一端空缺的候选。`--sym union` 则采纳所有单向候选。三种方法都先按原来的规则处理 NULL、并列和词表外词。若两方向都未提出某条边，三种方法都无法自动找回它。

```bash
python3 atelier.py align evidence/demo-model.json \
  'open the blue box and fill the blue bowl' 'ouvre la boîte bleue et remplis le bol bleu' \
  --sym grow-diag-final
python3 atelier.py score evidence/demo-model.json data/heldout.tsv --check-train data/train.tsv --compare
python3 atelier.py score evidence/demo-model.json data/coordination-probes.tsv --check-train data/train.tsv --compare
```

同一句中有两处 blue。正向后验分不清它们的位置，反向则把两处都指向同一个 bleu。扩边的邻域步骤找回正确的 `7-8`，最后的反向扫描多连了 `2-8`。在 JSON 里，`suggested` 是当前方法的建议，`additions` 给出新边来自哪个步骤，`effective` 是实际导出结果。复核同一模型、同一句对时，无论切换哪种方法，都优先采用已保存的完整人工边集，清空的修订也会保留。[复核往返测试](tests/test_symmetry.py)

| 数据与方法 | 命中/预测/金标 | 精确率 | 召回率 | F1 |
|---|---:|---:|---:|---:|
| 原始冻结留出 10 句，交集、grow-diag-final、并集各自结果 | 30/30/40 | 1.000 | 0.750 | 0.857 |
| 补充并列句 5 句，交集 | 19/19/40 | 1.000 | 0.475 | 0.644 |
| 补充并列句，grow-diag-final | 21/23/40 | 0.913 | 0.525 | 0.667 |
| 补充并列句，并集 | 21/23/40 | 0.913 | 0.525 | 0.667 |
| 补充并列句，同序基线 | 34/40/40 | 0.850 | 0.850 | 0.850 |

原始十句的两方向候选完全相同。为观察相异候选，另编了五个含并列动作、重复词和连词的句对，在执行比较前写好金标，训练仍只用原来的 40 句。补充例中扩边找回 2 个正确对应，也多出 2 个错误对应。同序基线在这组同序成分较多的句子上获得最高 F1。这五句只用于说明算法在特定结构上的行为，没有据此选择参数；其成绩与原留出分开报告。[原留出比较](evidence/v3-heldout.json) · [补充样例及金标](data/coordination-probes.tsv) · [补充逐句得失](evidence/v3-coordination.json)

2026-12-02 UTC 核读并实际编译了 fast_align 的 `atools`，固定提交为 `cab1e9aac8d3bb02ff5ae58218d8d225a039fa11`。本实现与该版按源、目标下标顺序扫描单向候选，区分邻域生长、正向最终扫描和反向最终扫描。将同一批正反向词边分别交给两个独立可执行入口，在 10 个原留出句、5 个并列句及 500 个固定种子随机位置矩阵上，515 次逐边比较全部相同。此比较验证给定方向边后的对称化流程；两个工具的训练模型不同。[固定版本上游源码](https://github.com/clab/fast_align/blob/cab1e9aac8d3bb02ff5ae58218d8d225a039fa11/src/atools.cc#L146-L264) · [比较脚本](tests/atools_parity.py) · [比较结果](evidence/v3-atools-parity.json)

如需重跑参照实验，在该固定提交的 fast_align 源码根目录编译，再回到本项目目录执行第二条命令。普通训练、评分及七项回归用例均可仅用 Python 运行。

```bash
g++ -O2 -std=c++11 -I. src/atools.cc src/alignment_io.cc -o /tmp/p11-atools
python3 -B tests/atools_parity.py /tmp/p11-atools
```

## 独立评审与交付记录

[独立评审与修复复验](docs/reviews/README.md) · [运行版本及证据摘要](project.json) · [同批作品与验收](../_lab/batches/20261202-bcb7c28963/report.md)
