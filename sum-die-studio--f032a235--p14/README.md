# Sum Die Studio · 从总和学一枚骰子

一名学生连续掷了两下，只记得总和是 7。可能是 1 与 6、2 与 5，或者 3 与 4。已知同一枚骰子还有几十回合的记录，这三种解释还一样可信吗？这个离线命令行工具从每回合的掷数和总和估计六个面概率，显示每个面在指定回合出现 0、1、2……次的条件概率，再用留出的回合检验预测。

## 运行一个完整课堂示例

进入本目录，用 Python 3.10+，只依赖标准库。作者验证环境为 CPython 3.12.14 / Linux。以下操作在临时目录中保存模型、订正记录和评分。随附的 24 回合原始记录及 900 回合留出集均为合成数据，模拟抄录订正专门用来观察模型变化。

```bash
out=$(mktemp -d)
python -B examples/replay.py "$out"
python -B studio.py explain "$out/model.json" examples/lesson.csv loaded-17-train-0007
```

第一条 Python 命令的实测输出为

```text
round loaded-17-train-0007: 7 -> 12
P(S2=12): 0.177696 -> 0.223782
original holdout mean NLL: 2.351095 nats/round
```

第二条命令按 1–6 面顺序返回六组条件分布。`count_probabilities[j-1][k]` 是面 j 在这回合恰好出现 k 次的概率；`expected_counts[j-1]` 是次数期望。双掷总和 7 中，两个面均为 6 的概率一定为零。订正为 12 后，6 面出现两次的概率为 1。在新一轮双掷前，模型预测总和 12 的概率则为 0.223782。这两项数值所用的证据不同。[已保存的两次推断与评分](examples/session/replay.json)

## 使用自己的记录

UTF-8 CSV 第一行为 `id,rolls,total`。每行记录一回合，ID 为惟一文本；掷数支持 1–12，总和必须介于掷数与其 6 倍之间。例如双掷总和 9 写为 `morning-1,2,9`。骰面固定为 1–6，所有回合使用同一组面概率。预测不需要安装、联网或密钥。

```bash
out=$(mktemp -d)
python -B studio.py train examples/lesson.csv "$out/model.json"
python -B studio.py predict "$out/model.json" 3
python -B studio.py explain "$out/model.json" examples/lesson.csv loaded-17-train-0007
python -B studio.py score "$out/model.json" evidence/raw/loaded-17-test.csv
python -B studio.py revise examples/lesson.csv loaded-17-train-0007 12 "$out/revised.csv"
python -B studio.py train "$out/revised.csv" "$out/revised-model.json"
```

`train` 按卷积系数做 MAP-EM，将面概率、起点与收敛状态、数据指纹及训练 ID 的 SHA-256 摘要保存为可重开的 JSON。三个起点仅按训练集目标选择。`score` 返回留出平均负对数似然、公平基线及两者之差；遇到重复训练 ID 会报错。应按独立的实际观测划分数据，保留原回合 ID。`revise` 写出新的 CSV，可留存原件比较。已有同名输出文件会被替换。所有操作均在本地 CPU 完成。

## 只看总和，可以知道多少

惩罚项相当于给每面加入 0.5 次虚拟观测。模型的 `compatible_records_per_face` 表示各面能与多少回合的总和相容；表中为 0 的面没有出现在任何可行组合里。若只观测到 12 回合的双掷总和 2，面 2–6 在所有回合都不可能出现，拟合时仍各分得 0.018519 概率。这个正值来自平滑。

只观测到 12 回合的双掷总和 7 时，两个不同起点给出几乎相同的惩罚目标 −18.872863，一个偏向 1 与 6，另一个偏向 2 与 5。条件面数依赖拟合参数，不能据此断言某回合真实出现了哪些面。`runs` 可用于检查目标相近但参数不同的拟合；`converged=false` 表示到达 600 步上限。当前没有对输入骰子是否同分布进行检验，也没有面概率的置信区间。[反例的实测模型](evidence/counterexamples.json)

## 留出实验

预先指定公平与偏置骰、两种样本量和三个种子。训练 CSV 仅含总和；各条件使用对应的独立 900 回合留出。表中列出三个种子的平均值。NLL 的单位为 nat/回合，TV 为六个面概率与真值的总变差，均以小为佳。[预定方案及三个参照](docs/protocol.md) · [全部 12 个逐种子结果](evidence/scores.csv) · [每回合原始 CSV](evidence/raw)

| 生成骰与训练回合 | 拟合 NLL | 公平 NLL | 真值 NLL | 面概率 TV |
|---|---:|---:|---:|---:|
| 公平 · 24 | 2.580269 | 2.473424 | 2.473424 | 0.293463 |
| 公平 · 600 | 2.478354 | 2.473424 | 2.473424 | 0.078048 |
| 偏置 · 24 | 2.441324 | 2.864921 | 2.362726 | 0.246014 |
| 偏置 · 600 | 2.365616 | 2.864921 | 2.362726 | 0.038490 |

**在声明范围内获得支持。** 预设偏置骰、600 回合下的三个种子分别比公平基线少损失 0.532251、0.500230、0.465435 nat/回合。在公平骰条件下，额外学习面参数反而使留出损失上升。有限样本能支持预测的改进，但仍可能给错具体面权重。训练集之间存在嵌套，同一种子的四种比较也未提供四个独立重复。

```bash
out=$(mktemp -d)
python -B v0_check.py
python -B -m unittest discover -s tests -v
python -B experiment.py "$out"
diff evidence/scores.csv "$out/scores.csv"
diff -r evidence/raw "$out/raw"
diff evidence/counterexamples.json "$out/counterexamples.json"
```

实验输出目录包括逐种子的完整训练与留出记录、12 组评分、稀疏反例模型。24 回合条件使用对应 600 回合训练文件的前 24 条。相同 CPython 环境可字节对比；不同版本的浮点库可能在末位有差异。

## 文件与许可

核心卷积、E 步及条件面数在 [die.py](die.py)。公开命令在 [studio.py](studio.py)，复现实验在 [experiment.py](experiment.py)。使用的工具是 Python、unittest、命令行及公开教学文献。项目作者负责本实现、原创合成数据和自测，源码、示例与合成数据按 MIT 许可分发。参照资料保留各自许可，本项目只链接来源。[许可证](LICENSE) · [阶段记录](docs/iterations.md)

### 哪些预测会因等价解释而改变

```bash
python -B studio.py modes examples/sevens.csv 2
out=$(mktemp -d)
python -B studio.py train examples/sevens.csv "$out/model.json" --diagnose-rolls 2
```

180 条合成回合全部是双掷 7。六个固定起点产生三个可区分的近最优模型；三者训练对数似然均为 −126.758210，惩罚目标均为 −140.626450。它们对双掷 7 的预测均约为 0.494498，对未见总和 2 的预测分别为 0.24724516、0.00000191、0.00000191。结果中 candidates 保存实际六面向量、起点编号（0 起算）和从总和 N 到 6N 的整幅预测；outcomes 同时列出对应训练频数及预测范围。默认模型继续使用原来的三个起点。有限起点得到的范围仅覆盖找到的候选。[逐候选报告](evidence/sevens-modes.json)

### 区分回合抽样波动与拟合模式分歧

```bash
python -B studio.py bootstrap examples/sevens.csv 2 2 --repeats 40 --seed 42
python -B studio.py bootstrap examples/lesson.csv 2 2 --repeats 40 --seed 42
```

两条命令估计新一轮双掷得到 2 的概率。按掷数分层，在各层中以完整回合有放回重抽样；每份重新拟合六起点。default 是原版默认选择，low、high 是本次近最优模式代表的最小和最大预测。每列各自跨重复计算分位数；代表与默认点可能有合并容差内的差异。

在全是 7 的数据中，40 份重抽样频数完全相同，默认预测始终为 0.247245，而每份都有模式代表预测约 0.00000191。在 24 回合课程数据中，默认预测的 2.5%、50%、97.5% 分位数为 0.000237、0.000752、0.023187。两种变化描述的是独立回合、固定掷数设计及有限起点下的敏感性；40 次的尾部分位数较粗，未校准频率学覆盖率。两个 JSON 保存每次重抽样的频数、模式数和预测。[全为 7 的重抽样](evidence/sevens-bootstrap.json) · [课程重抽样](evidence/lesson-bootstrap.json) · [预定方案](docs/protocol.md)
