# Keyhand Reader · 个人手键练习

同一段练习里，短划和长点可能一样长。Keyhand Reader 从你标过文字的手键记录学习点、划、码内间隔、字母间隔和词间隔，用自选词表解出一段新练习。它把每个候选的分数和每段实测时长放在一起，供你核对后重训。

需要 Python 3.10+，只用标准库。在本目录运行：

```sh
python3 -B demo.py
python3 -B -m unittest -v
```

演示中的一次误识有 11 个时段。模型给 `SO` 54.67%，给 `GO` 45.33%。练习原标签为 `GO`，确认后把这条记录加入内存中的训练集。基准数据仍可原样复现。[演示实录](evidence/demo.txt) · [完整留出结果](evidence/holdout.json)

## 用自己的手键练习

1. 准备一份每行一个词的纯文本词表，支持 ASCII 的 A–Z 和 0–9。可用 `examples/words.txt` 开始。
2. 在支持 SGR 鼠标报告的本地 POSIX 终端运行 `record`，按住左键表示按下电键，松开后继续下一笔。最后一次松开后按 Enter 保存。鼠标式手键适配器使用相同输入协议；当前没有接入实体手键台验证。
3. 给每段记录唯一的编号，将确实发送的文字加入校准集。多录几条含点、划、多个字母和多个单词的例子，让五类时长都出现。
4. 对新录制的短句运行 `decode`。核对候选与逐段归因后，用 `correct` 保存带有人工标签的独立副本，重新训练。

```sh
python3 -B reader.py record --id session-01 -o session-01.json
printf '[]\n' > my-first-corpus.json
python3 -B reader.py correct my-first-corpus.json session-01.json "EAST PIER" -o corpus-01.json
python3 -B reader.py train corpus-01.json -o my-model.json
python3 -B reader.py record --id session-02 -o session-02.json
python3 -B reader.py decode my-model.json examples/words.txt session-02.json --top 3
python3 -B reader.py correct corpus-01.json session-02.json "GO EAST" -o corpus-02.json
python3 -B reader.py train corpus-02.json -o my-model-02.json
```

将示例文字替换为实际发送的内容。确认的文字必须与观测按键次数一致；多按或漏按需要重录或修正独立原始记录。对同一编号改标签会保留来源字段和变更历史。每个 `-o` 需要新文件名，省略时输出 JSON 至标准输出。标准输入与错误输出都需连接终端才能交互录入；普通模型与 CSV 工作流跨平台运行。

已有键控记录器时，提供列名为 `time_ms,state` 的 CSV，严格交替 `down` 和 `up`，时间戳递增。导入后仅保留边沿间隔，不使用起始时钟的绝对值。JSON 中 `ms` 的偶数下标表示按住时长，奇数下标表示松开时长，单位毫秒。支持 1 至 2001 个时段，每段 1e-6 至 1e12 毫秒。

```sh
python3 -B reader.py import-edges examples/edges.csv --id csv-01
python3 -B reader.py train examples/train.json -o timing-model.json
python3 -B reader.py decode timing-model.json examples/words.txt examples/practice.json --top 4
python3 -B reader.py evaluate examples/train.json examples/holdout.json examples/words.txt
```

## 如何读分数

训练把每条人工标注转成点划与三类间隔序列，对每类的对数时长分别估计均值及总体标准差，标准差下限为 0.12。若已知本次节奏比校准慢 20%，可在 `decode` 加 `--scale 1.2`，将所有类的典型时长乘以 1.2。每条记录仅使用一个速度乘数。

解码器考虑能恰好解释全部按键数的所有词典短语，以相同先验比较它们的对数似然。动态规划累积全部路径质量，并保留各位置最佳的若干文本。输出含实际可行短语数、候选的条件份额、其余短语总份额，以及首选的逐时段类别、标准化偏差 `z` 与对数密度。首选份额低于 80%、任一时段偏离超过 3.5 个标准差、或仅有一个可行候选，均标记为 `review`。按键数无解时返回 `no_match`。

**份额的分母只含所给词表、按键数、模型和速度允许的短语。** 例如练习者发了一个拖短的 T，词表却仅有 E。即使这次按下恰好符合 E 的典型长度，E 也会获得 100% 并要求确认。词表和时长无法证实练习者的意图。

## 实测和模拟的结果

| 样本 | 完整记录切分 | 学习模型首选正确 | 固定时长比首选正确 |
|---|---|---:|---:|
| 项目合成的短划手键短句，逐条独立生成 | 训练 12 条，留出 24 条 | 23 / 24 | 11 / 24 |
| 公开手工按键数据 A–J，仅有按下时长 | 训练 356 个字母，留出 94 个字母 | 91 / 94 | 92 / 94 |

两套对照都只从训练数据估计共同的基准时间单位，其余按 ITU 固定比例。完整短句的前 3 候选覆盖真值分别为 24 / 24 和 19 / 24。实测 A–J 中，学习模型多错一个字母。数据没有松键间隔、操作员或会话标识，无法由此估算完整人类短句或跨会话表现。模拟的压短划适合检验算法差异。[实测逐错行号与原始行示例](evidence/human-presses.json)

实测样例的第 81 行标签为 C，四次按下为 358.121、142.844、459.678、124.999 ms，模型依次归因为划、点、划、点。复算使用下列命令；字节与原记录哈希不符时程序退出。

```sh
curl -fsSL -H 'Accept: application/vnd.github.raw+json' \
  https://api.github.com/repos/obedbabington/tiny-ml-morse-decoder-rpi5/git/blobs/03175963dc492883ba451b2844653710020130c3 \
  -o human-morse.csv
python3 -B press_study.py human-morse.csv
python3 -B evidence/review_oracle.py
```

实测记录按各字母在文件中的序号每五条留一条，从首条开始。整个字母的所有按下时长位于同一侧。全句基准在训练与留出间检查编号及整个时长序列指纹。手工重训后需要另留新记录评估。[版本与独立复验](docs/review.md) · [需求、参照与数据来源](docs/sources.md)
