# Score Step · 单声部演奏逐音对齐

给两份按起音排序的音符表，查看演奏里的每个音对应谱上的哪一个。工具标出错音、漏音和多弹的音，显示模型在各个对应关系上分配的概率。音乐研究者可以修改有疑问的配对，保存标注，再训练一份适合自己的模型。全流程在本机运行，使用 Python 3.10+ 标准库。

## 第一次使用

在本目录运行。演示有两处同音的 C5，演奏只留下一个。模型在渐快段把它给了第四个谱音，第三个谱音被标为漏音。两行的概率都接近 0.6，编写样例时记录的真值恰好相反。

```sh
python score_step.py demo
python score_step.py train examples/train.json -o model.json
python score_step.py align examples/rehearsal.json --model model.json --review rehearsal.tsv
```

复核表首行的 SHA-256 绑定曲名、演奏标识和两边的全部音高及起音。保留首行，下面两列用从 1 开始的音符编号。旧版两列表无法识别来源，请从原演奏重新导出后转录配对。拍位与秒数保留输入单位。扩展选项 `--json` 输出每一行的数值概率和整条路径的联合概率。编辑 TSV 时将第三和第四行对应关系从 `3 ↔ - / 4 ↔ 3` 改为 `3 ↔ 3 / 4 ↔ -`。示例修订表可用于直接重放。

```sh
python score_step.py correct examples/rehearsal.json examples/rehearsal-corrected.tsv -o rehearsal-labeled.json
python score_step.py train examples/train.json rehearsal-labeled.json -o revised-model.json
python score_step.py align examples/rehearsal.json --model revised-model.json
python score_step.py evaluate examples/heldout.json --model model.json
python -m unittest -v
```

新模型已见过这段渐快演奏。评估旧测试集时工具会报告泄漏，换一组独立曲目才能测量新模型的泛化表现。

## 用一个已确认的音符修复整段

研究者在谱面与演奏中确认一个对应关系后，可以让模型重新对齐其余音符。在示例渐快段确认谱音 3 对演奏音 3，其余行由模型补全。

```sh
python score_step.py align examples/rehearsal.json --model examples/model.json --anchor 3:3 --review confirmed.tsv
python score_step.py correct examples/rehearsal.json confirmed.tsv -o confirmed.json
```

可重复添加 `--anchor S:P`。两个编号序列都须严格递增。解码在完整乐句保留原有节奏特征，仅允许经过所有确认配对的路径。每个格点须在两侧消耗相同数量的确认点，跨过一个确认点必须同时取用两侧的音。Viterbi、配对后验和路径概率均在这个受限集合内重新计算。示例整段路径从 MMDMMMM 变为参考标注 MMMDMMM，条件概率为 0.971。人为把第三个谱音错配到第二个演奏音时，错误路径的条件概率也达 0.976。概率的解释取决于确认点可信。[正确锚点复演](evidence/v3/confirmed-rehearsal.txt)

## 输入与复核

输入是一条 JSON 记录。训练与评估也接受这样的记录组成的数组。

```json
{"piece":"my-excerpt","take":"first take","score":[[60,0],[64,1],[67,2]],"performance":[[60,0.42],[66,1.43]],"path":"MDM"}
```

每组数字分别是 MIDI 音高和起音位置。乐谱用拍，演奏用秒，独立起点和常数速度缩放会在特征中消去。`piece` 在同一曲目的多次演奏之间应保持一致。只有训练和评估需要 `path`。`M` 同时消耗两侧一个音符，音高不同时记作错音。`D` 消耗谱音、`I` 消耗演奏音。TSV 的 `-` 表示此侧缺音。每侧编号必须依次全部出现一次。空列表允许表示空乐谱或静默演奏。和弦、回跳、未展开的反复、音频和 MIDI 二进制文件超出此输入格式。每个格点保存边和后验，单次限定 80,000 格，较长的曲目需按乐句切段。

## 模型与核查结果

这是带条件对数似然的线性链格点模型。每条 M/D/I 边使用十个参数中的相应项，包括音高差分档、独立归一化的起音位置差、插音与邻音的时间间隔。路径得分为边分数之和。训练从零开始，用前向与后向遍历计算期望特征，用有监督标注的实际计数减去期望计数，采用 AdaGrad 和 L2 正则化更新。真正保存的权重、训练曲目名和谱面指纹均在 [model.json](examples/model.json)。推理用 Viterbi 与回溯给出全局最优编辑路径。省略某个谱音的概率会累加该音在不同演奏位置被删除的全部路径概率；插音同理。后验只反映本模型内部的歧义，未在真实演奏上校准。

V0 在短序列上穷举所有编辑路径。重复音对单音有两个同分最优解，要求界面同时交代不确定性。[可运行验证](evidence/spike.py) · [原始输出](evidence/v0.txt)

V1 在九条人工编写的练习演奏（八首不同练习曲）上训练，使用训练前单独写好的六首短曲测评。基线为固定 Levenshtein 代价（等音 0，替换、插入、删除各 1）；两者均允许配错音，等分按 M、D、I 顺序回溯。计算全部匹配音符 ID 对的微平均 F1，另计整首完全正确的数量。模型配对 30/31、F1 0.968、整首 5/6；基线 29/31、F1 0.935、整首 4/6。Quarry Echo 的拍位区分了同音，Chalk Bird 的渐快打破了线性时间假设。Two Bells 的重复音设计使两种解释对称，命中真值依赖平分选择。Octave Desk 的移调把整段变成成串的替换，不能将音高诊断解读为演奏失误。样本极小且全为作者构造，没有关于真实演奏准确率的推断。测试覆盖穷举概率、模型重训、纠正、变调/改名泄漏和空序列。[逐曲测评](evidence/evaluation.json) · [失败轨迹](evidence/rehearsal.txt)

## 需求与参照

- (n)ASAP 团队在一千余条钢琴演奏上研究音符对齐，实际使用 Parangonada 逐份检查对齐结果，并报告装饰音、自由速度等困难。这直接支持将编辑、复核和保存做成一个工作流。本项目未使用 ASAP 的钢琴数据训练。[论文与方法](https://doi.org/10.5334/tismir.149)
- Partitura 教程区分分谱拍位、演奏时间与独立的对齐记录。这里沿用分开的时间轴以及对音符引用的思路，选用可手写的 JSON 和 TSV。[Partitura 教程](https://partitura.readthedocs.io/en/latest/Tutorial/notebook.html)
- Matchmaker 面向实时伴奏和翻谱，以实时性约束处理音频或 MIDI。此处选择离线整段路径推断，为研究者提供回溯、整张格点的精确后验和可重训的编辑判据。[Matchmaker 项目说明](https://github.com/pymatchmaker/matchmaker)

资料于 2026-12-01 查阅。训练曲和演示曲由作者编写。另用独立来源的真实钢琴演奏做了下列小范围评估。

## 外部曲例与适用范围

固定 V1 模型，取 Matchmaker 基准 (n)ASAP 文件名排序后最前的三首不同巴赫赋格，每首选第一份演奏。每份从谱表 1 的声部 2 起始取至多 24 个谱音，遇到和弦则在和弦前截断。取该声部音符匹配或遗漏的源标注，保留演奏原始音高和相对时序。声部归属借助源标注，未配对的额外演奏音无法归到这一声部。这项检验衡量已分离声部上的匹配和漏音；没有测试从混合 MIDI 自动拆声部、独立识别插音或校准真实置信度。原始注释来自 (n)ASAP 的对齐程序。

| 三个声部片段 | 正确配对 / 参考配对 | 整段完全一致 |
| --- | --- | --- |
| 等代价基线 | 61/63 | 2/3 |
| 自动模型 | 59/63 | 2/3 |
| 每段人为提供一对位置 | 60/63 | 2/3 |

确认点按统一规则取第八个或此后最早的已配对谱音，直接从参考标注提供。在 BWV 858 的重复装饰音中，固定基线 18/20，自动模型降至 16/20，给一个确认点后为 17/20。这一次只多找回了所提供的那一对，额外错误仍在。逐曲结果另有排除确认对后计算的 F1。三个短片段取自在训练集以外的三个曲目，没有合并编写样例和外部样例的指标。人工样例中的模型优势没有在这组录制演奏上重现。[逐曲路径与原始文件摘要](evidence/v3/source-comparison.json)

首次取得三份固定版本的源文件后，可完全离线复跑。Python 脚本核对每个文件的 SHA-256。仓库分发计算结果和提取脚本，原始数据由来源仓库提供。

```sh
python source_benchmark.py external-cache --fetch
python source_benchmark.py external-cache
```

外部音符资料来自 Foscarin 等的 ASAP、Peter 等的 (n)ASAP 以及 MAESTRO 录制项目，经 Matchmaker 基准提供。符号数据受 CC BY-NC-SA 4.0 许可。此处做了声部选择和短片段截取，未使用音频。[数据与作者署名](https://github.com/pymatchmaker/matchmaker-benchmark-data/blob/07f176614f2b00a3373e772ba684ba896ff44a41/asap/ATTRIBUTION.md) · [许可](https://creativecommons.org/licenses/by-nc-sa/4.0/) · [阶段与验证](ITERATIONS.md)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
