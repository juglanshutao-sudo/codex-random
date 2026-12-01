# Folio · 多语段落复核台

给整理多语种文稿的编辑。用自己标注的段落训练语言模型，逐段查看建议和支持它的似然差距。数堂课、展览或期刊可分别训练。遇到人名、混语或陌生语言，编辑可以保留空标签，或写入人工判断与原因。只需 Python 3.10+ 标准库。

## 从访客须知开始

在项目目录下运行以下命令。每一步均可在新的终端进程中执行。

```sh
work=$(mktemp -d)
python3 folio.py train examples/train.jsonl examples/calibration.jsonl "$work/model.json"
python3 folio.py evaluate "$work/model.json" examples/test.jsonl
python3 folio.py review "$work/model.json" examples/visitors.txt "$work/visitors.sqlite"
python3 folio.py show "$work/visitors.sqlite" --segment 1
python3 folio.py edit "$work/visitors.sqlite" 5 --label mul --note '访客须知中此句含法语和英语'
python3 folio.py show "$work/visitors.sqlite" --segment 5
python3 folio.py show "$work/visitors.sqlite" > "$work/labels.jsonl"
```

第 1 段建议 en，第 2 段建议 fr。第 3 至 5 段交给编辑。第 5 段的法语交叉熵为 3.664 bits/byte，西班牙语为 4.030，两者相差 0.366。它超出本次校准的绝对交叉熵上限 3.5。编辑保存 mul 后，重开仍能分别看到原候选、拒答原因、最终标签和理由。撤销一次覆盖可执行下列命令。撤销也保留在历史中。[重开记录](evidence/reopened-v1.jsonl)

```sh
python3 folio.py edit "$work/visitors.sqlite" 5 --reset --note '恢复机器建议'
```

## 换成自己的语料

训练、校准与测试各用一个 UTF-8 JSON Lines 文件。一行是一个文档，文档内一个或多个段落共用一种语言标签。来自同一作品的各页请放在同一集合内。标签可用小写字母起始，后接小写字母、数字和连字符。机器只建议训练集中出现的标签。

```json
{"id":"quai-notice-07","lang":"fr","passages":["Le prochain bateau partira demain matin.","Gardez votre billet jusqu’à la sortie du quai."]}
```

训练集至少包含两种语言。校准集须含每种已训练语言，以及至少一个 und（信息不足或不支持语种）或 mul（段内混语）文档。测试集可含这两类。校准集决定拒答门槛，最终测试集仅供计分。程序拒绝跨集合复用文档编号、集合内重复编号，以及归一化后相同的段落。更名和改写过的同一作品仍需编辑自己检查。

待复核原稿为 UTF-8 纯文本。空白行分段，单个换行保留在段内。导出的 start 与 end 是 Unicode 码点的左闭右开位置，可用 Python 的原文切片复原。每行带原文与模型 SHA-256，支持模型文件不在场时离线重开。训练输出和新笔记本使用新文件名，同目录暂存并在写完后一次发布。已有笔记本的修改用 SQLite 事务记录；重复编辑追加一条有时间和序号的判断。出口为 JSON Lines，空建议或撤销覆盖表示为 JSON null。错误会打印到标准错误并退出 2。

## 怎样解读证据

先将段落做 Unicode NFKC、大小写折叠和空白规整，编码为 UTF-8。在每种语言上统计 1、2、3 字节连续片段；段落边界重置上下文。单字节概率使用加 0.5 平滑，字母表含 256 个字节。已有上下文 h 的条件概率用下式回退，未见的上下文直接使用更短一级。

```text
P(b | h) = (count(h,b) + 8 × P(b | suffix(h))) / (count(h) + 8)
H_lang = -sum(log2 P(observed byte | context)) / number of bytes
```

交叉熵较低的候选排名靠前。输出列出每个标签的交叉熵、第一与第二名之差、有效字母数和字节数。short 表示字母过少，close 表示差距不足（平局一定拒答），poor_fit 表示最优候选也很难解释原文。训练在校准集上搜索这三个门槛的组合；默认要求所有自动接受项的经验精度至少为 0.95，从满足条件的规则中取答对段数最多者。可用 `--precision 0.9` 等值改变该取舍。候选全部拒答时无法拟合。输出不把似然差值当作正确概率。以单一门槛处理各语言，在语料很小、领域变化时会漏掉明明可判的段落。

## 验收记录

项目原创训练集有 15 个文档、30 段。校准另有 13 个文档、30 段，9 段被接受且答对。留出的 9 个新文档、22 段中，有 12 个单语段、10 个信息不足、陌生语言或混语段。原始排名在 12 个单语段中选对 11 个。拒答规则只接受 4 段且全对，另 18 段留给编辑。英语测试段 4 个均被拒答。数据量与文本类型限制这些比率的外推。[留出集结果](evidence/test-v1.json)

另用机器已安装的 Git、GTK 与 GIMP 的 GNU gettext 目录进行软件界面文本跨领域复验。每个目录按英文原句哈希顺序取 20 个互不重复的对齐项，每项包含英语、法语和西班牙语，共 180 段。规则固定后计算：原始排名正确 158 段，自动接受 35 段、全对。这里英语只接受 4/60。选样会排除占位符、极短字符串及翻译相同的字符串，结果适用于这一子集。脚本从本机 .mo 文件复现，仓库只收录结果与文件摘要。[外部目录结果](evidence/catalog-v1.json) · [取样脚本](evidence/catalog_eval.py)

```sh
python3 -B -m unittest -v
python3 -B evidence/v0_probe.py
python3 -B evidence/catalog_eval.py "$work/model.json" --root /usr/share/locale
```

## 工作流依据与已有系统

- Helsinki-NLP 的 OpusFilter 已在平行语料处理流程中用语言识别给文本打分和过滤。由此推断，对不能直接丢弃的原稿，逐段保存失败原因和人工判断有使用场景。此处以公开处理流程作为需求依据，尚无编辑访谈。[OpusFilter](https://github.com/Helsinki-NLP/OpusFilter)
- Lingua 的文档演示了同形词、短句和最小相对差距的取舍。本项目用校准文档选择接受阈值，并把交叉熵和拒答记入审阅笔记。[Lingua 使用说明](https://github.com/pemistahl/lingua-py#112-minimum-relative-distance)
- fastText 提供支持 176 种语言的预训练识别模型，使用 UTF-8 输入。本项目的候选集合由编辑提供的标注文本决定；附带示例只训练三种语言。这里没有运行 fastText 或 Lingua 的准确率对照实验。[fastText 语言识别模型](https://fasttext.cc/docs/en/language-identification.html)

项目 20261201-fen-781d-P14，负责人 /root/p14。模型、样例、复验脚本均为本项目编写。模型与校准均在本机运行。[阶段记录](STAGES.md)
