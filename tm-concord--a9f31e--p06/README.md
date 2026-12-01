# TM Concord · 双语先例检索

拿到一份旧翻译记忆，想知道“空气滤芯”以前怎么译？选择源语言和目标语言，查阅同一翻译单元中的原文、译文和出处。Python 3.10+，无需安装依赖。以下命令均在本目录运行。

```sh
python3 concord.py examples/workshop.tmx --from en-US --to zh-CN -q 'air filter' --mode phrase
python3 concord.py examples/workshop.tmx --from zh-CN --to en-US -q '空气' --mode phrase
python3 concord.py examples/workshop.tmx --from en-US --to zh-CN -q 'Replace the air filters.' --mode fuzzy --min-score .45 --format tsv -o candidates.tsv
python3 concord.py examples/CG6400-cs.tmx --from en --to cs -q 'Help menu' --mode phrase --format json -o help.json
```

第一条找出三个译例。第二条反查含中文短语的原文。第三条优先返回 “Replace the air filter.”。第四条使用随附的真实 LibreOffice 指南翻译记忆，第 7 个 TU 的译文为 “Nabídka nápovědy”。通过 JSON 中的 file、unit、source.index、target.index 能重新定位同一条记录，序号从 1 开始。tuid 可缺省或重复。原 TU 和 TUV 上的 prop 属性记录了资料中实际存在的文档名等元数据。[样本来源和许可](examples/SOURCES.md)

## 如何选择候选

- `--mode phrase` 优先完整相同的句段，其次是边界完整的连续短语，再按较短正文和输入顺序排序。归一化搜索使用 NFKC、Unicode case folding 和空白折叠，导出保存正文的原始大小写和标点。汉字、日文假名和韩文音节可以按子串匹配，其他字母数字间不能截取半个单词。
- `--mode fuzzy` 对归一化整段计算带起止标记的字符三元组多重集 Dice，相同三元组的最小计数求和，再除以两个多重集总数的一半。分数表示表面字符的相似性。短查询查长句宜选 phrase。默认 `--mode auto` 排序顺序为整段、短语、达到门槛的近似先例。整段/短语的 1.0 表示满足匹配规则。
- 可在一个命令中列出多个 TMX 文件。每个 TU 内按大小写无关的**完整语言标签**配对，可反向检索。相同语言有多个可用 TUV 时逐对呈现；地区标签各自独立。每侧须提供语言标签，并至少有正文或非空子流。每文件报告列出语言分布和不可配对单元数。
- 标准 TMX 标签 hi 的文本、成对代码间的正文和每一段尾文本均参与检索；bpt/ept/it/ph/ut 的原生实现代码不参与。ph 形成空格边界。sub 子流逐项保存在 JSON/TSV，默认索引正文；可用下列选项查子流。上游若用转义字符存储自己的标记（例如字面文本 `<f0>`），输出保留原文。
- `--limit` 控制保留的结果数，默认 15；total_hits 仍记录全部命中。按输入顺序扫描，无需创建索引。最高相似度候选占据前列；相同排序依据的候选保持输入顺序。

## 查图示标题与嵌入译文

图片替代文本、脚注等可能放在 TMX 的 sub 元素中。以下两条命令检索含英文标题的所有子流，第二条可保存给编辑者复核。

```sh
python3 concord.py examples/captions.tmx --from en --to fr -q 'Filter diagram' --scope subflows --mode phrase
python3 concord.py examples/captions.tmx --from en --to fr -q 'Filter diagram' --scope both --mode phrase --format json -o captions.json
```

第一条命中 TU 1 的源子流 2 和 TU 2 的源子流 1。TU 1 的法文把两幅图对换了顺序。每一行给出源命中及目标段全部子流，供结合上下文确认。源和目标的子流序号分别按各自 XML 的 sub 开始标签排序，从 1 起。TU 2 的正文为空，仍能通过图示标题找回。对照[可重开的子流结果](examples/subflows.json)。

`--scope main` 为默认，`subflows` 只查子流，`both` 同时查两者，每一处匹配的源正文或子流在每一可用目标语段下独立成行。JSON 的 hit.flow、hit.index、hit.text 和 TSV 的 hit_flow、hit_subflow、hit_text 指向具体命中。正文索引在 JSON 为 null，在 TSV 为空。重复出现的查询词在同一子流内只计一次。

## 输出与复核

默认终端输出原译对和位置。`--format json` 含查询参数、文件统计及嵌套来源。TU 和 TUV 的每个 prop 保留原顺序、type、value、显式语言（lang）及可用的 o-encoding。`--format tsv` 第一行为字段名，包含可带换行的引号字段，适合用 Python 的 csv 模块按 excel-tab 方言打开。可对照[短语 JSON](examples/phrase.json)、[近似 TSV](examples/fuzzy.tsv) 和[真实检索输出](evidence/real.json)。退出码 0 有命中，1 无命中，2 为参数或输入输出错误。`-o` 在全部输入成功解析后原子替换输出。无命中也会输出有效的空结果。失败时已有导出保持完好。

```sh
python3 -B evidence/probe.py
python3 -B -m unittest discover -s tests -v
```

[需求、参照和验收](DESIGN.md) · [迭代、真实语料误匹配及验证](evidence/iterations.md)

[独立评审、修正情况与最终复验](docs/review.md)
