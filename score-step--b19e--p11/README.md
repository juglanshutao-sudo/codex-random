# Score Step · 单声部演奏逐音对齐

给两份按起音排序的音符表，查看演奏里的每个音对应谱上的哪一个。工具标出错音、漏音和多弹的音，显示模型在各个对应关系上分配的概率。音乐研究者可以修改有疑问的配对，保存标注，再训练一份适合自己的模型。全流程在本机运行，使用 Python 3.10+ 标准库。

## 第一次使用

在本目录运行。演示有两处同音的 C5，演奏只留下一个。模型在渐快段把它给了第四个谱音，第三个谱音被标为漏音。两行的概率都接近 0.6，编写样例时记录的真值恰好相反。

```sh
python score_step.py demo
python score_step.py train examples/train.json -o model.json
python score_step.py align examples/rehearsal.json --model model.json --review rehearsal.tsv
```

左右两列用从 1 开始的音符编号。拍位与秒数保留输入单位。扩展选项 `--json` 输出每一行的数值概率和整条路径的联合概率。编辑 TSV 时将第三和第四行对应关系从 `3 ↔ - / 4 ↔ 3` 改为 `3 ↔ 3 / 4 ↔ -`。示例修订表可用于直接重放。

```sh
python score_step.py correct examples/rehearsal.json examples/rehearsal-corrected.tsv -o rehearsal-labeled.json
python score_step.py train examples/train.json rehearsal-labeled.json -o revised-model.json
python score_step.py align examples/rehearsal.json --model revised-model.json
python score_step.py evaluate examples/heldout.json --model model.json
python -m unittest -v
```

新模型已见过这段渐快演奏。评估旧测试集时工具会报告泄漏，换一组独立曲目才能测量新模型的泛化表现。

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

资料于 2026-12-01 查阅。所有示例曲、演奏、标注、代码与输出为本项目创建；第三方程序仅作为设计参照。
