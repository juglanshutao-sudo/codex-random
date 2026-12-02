# Merge Lexicon · 看懂分词器学到了什么

给一份自己的语料，学习一小套按顺序应用的字节对合并规则，再到新文件里追问：一个词为什么拆在这里？能从哪两个片段合成？保存模型后，接收者可独立编码、解码，逐级追到原始字节。

随附海港记录是专门编写的训练样本，独立的留出集有七条记录，涵盖六种语言、组合附加符、制表符和表情。训练得到 64 条规则。留出数据的 129 个字节变成了 **82 个 token**。测试中的希腊语词 κύμα 仍需 8 个 token；混合标签从 16 个缩到 12 个。全部原样解码。token 数服务于分词成本对照，JSON 文件大小属于另一种指标。

## 自行使用

项目目录下运行，Python 3.10+ 标准库；实际检查环境为 CPython 3.12.14。以下命令从原始文件构建新模型，再用另一个进程打开它。model.json、ids.json、back.bin 是这里指定的输出文件。

```sh
python3 -m unittest discover -v
python3 merge_lexicon.py train model.json examples/train.txt --merges 64 --min-count 2
python3 merge_lexicon.py inspect model.json
python3 merge_lexicon.py encode model.json examples/probe.txt > ids.json
python3 merge_lexicon.py decode model.json ids.json back.bin
python3 merge_lexicon.py explain model.json examples/probe.txt
python3 merge_lexicon.py audit model.json examples/heldout.jsonl
python3 -c "from pathlib import Path; assert Path('back.bin').read_bytes() == Path('examples/probe.txt').read_bytes()"
```

train 可接收多个文件，重复出现的词按次数加权。encode、decode、explain 均按原始字节读写，支持无效 UTF-8。audit 输入是 UTF-8 JSONL，每行 id（唯一）、language（人工给的语言标签）、text（未归一化文本）。错误输入返回状态 2。模型和解码文件写入成功后在同一目录原子替换对应输出；使用独立输出路径。

## 如何读一条规则

基础 ID 0–255 就是字节值。rank 从 0 开始，规则的 token ID 为 256 + rank。训练内同频的 pair 按两个 ID 的数值字典序选最小值。选中后，从左向右互斥地替换。用三份 aaaaa 加上两份 aa，a+a 是 14 次相邻命中，却只能替换 8 次。inspect 把两者分列为 adjacent 与 replacements。每个文件独立；ASCII 空格、换行、回车、制表、纵向制表、换页都是单独 token。其他标点、Unicode 空白均按非 ASCII 空白字节参与词内合并，无大小写折叠。

explain 中 start、end 以文件首字节为零，区间含左不含右。hex 逐字节准确，只有整个 token 可独立解为 UTF-8 时才有 text。lineage 按从根到叶的前序列出每个内部节点；split 是两个孩子的绝对分界，0–255 的子 ID 即叶。合并树、输入片段和训练计数可以相互核对。

模型 JSON 带固定版本与边界策略。加载时检查字段、重复键、整数类型、前向引用、重复对、空白跨越、计数合法性、展开长度和文件上限。规则上限 8,192，单 token 最长 1,024 字节，模型上限 2 MiB。课程规模下的全量重算优先保持算法可读。文件和解释装入内存，不宜对大型连续二进制文件或百万词语料使用。小型自编样本只能说明这一训练结果；目标是审计学习过程，不代表生产词表或通用语言质量。

## 哪些规则在新文本里用到了？

`python3 merge_lexicon.py audit model.json examples/heldout.jsonl --curve` 会列出每条规则在训练集和留出集的实际替换次数，以及只保留此前规则时的留出成本。读取整棵合并树才数得出已被更大 token 吸收的子规则。64 条训练规则中，37 条在这七条独立文本中有贡献。例如 rank 0 的 ma 在训练中节省 16 个 token，在留出集中节省 3 个。

|保留前几条规则|0|16|32|48|64|
|---|---:|---:|---:|---:|---:|
|留出 token 总数|129|114|102|89|82|

[完整的 64 个预算点及每条规则贡献](evidence/prefix-curve.json)。测试对每个预算分别加载截断模型，重新编码全部文档以复核曲线。

## 编码速度与核查

`python3 benchmark.py` 在相同模型、相同输入上对照原来的逐规则重放和当前的邻接优先队列。每次都比较完整 ID 和字节边界。通用编码按 (rank, 左侧位置) 依次合并，并只为新邻居放入候选项。纯同字节段只可能命中该字节组成的规则，可以批量处理。三个样例在本机三次测量的中位数比值分别为 2.99、35.29、9.03，依次为小型海港语料、512 条规则的合成词表和 4,096 个相同字节。计时只涵盖编码，不含训练与加载；短输入的计时容易受主机调度影响。[原始秒数与输入摘要](evidence/benchmark.json)。

## 材料

- [原始训练输出](evidence/train-output.json)、[可直接打开的模型](evidence/model.json)、[逐文档留出成本](evidence/audit.json)、[字节解释](evidence/probe.json)与 [ID](evidence/probe-ids.json)。
- [参照与工作流依据](REFERENCES.md)、[迭代与实测](VERSIONS.md)。项目负责人为本批 P11。代码、海港语料和测试为本项目编写，五词手算基准引自所列课程。本目录未单独声明软件许可证。参考作品的出处及其使用方式见参照表。实际使用 Python、unittest、curl 和终端字节比较。
