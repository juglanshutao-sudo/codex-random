# Variant Folio · 见证读本与校勘表

从一份 TEI P5 内嵌平行分段版，读出指定见证的文本，把异文逐处排成表，并将采用的读法定位到原 XML。适合需要在发表前复查录入的校勘编辑。Python 3.10+、lxml 4.9+。所有命令在本目录执行。

```sh
python3 -m pip install -r requirements.txt
python3 variant_folio.py witnesses examples/chaucer.xml
python3 variant_folio.py read examples/chaucer.xml La
python3 variant_folio.py table examples/chaucer.xml -w La -w Hg
python3 variant_folio.py audit examples/chaucer.xml --strict > report.json
```

La 的输出为 `Experiment thouh none auctorite`，Hg 为 `Experience thogh noon Auctorite`。可将 TSV 导入电子表格；`-w` 可重复，默认采用文档中的见证顺序。表中每个见证都有读法列和状态列。较长的引号、制表符或换行按标准分隔格式转义。

### 检查正在编校的版本

```sh
python3 variant_folio.py read examples/work-in-progress.xml B --strict
python3 variant_folio.py audit examples/work-in-progress.xml --policy negative > wip.json
```

第一条保留正文，把缺失和冲突显示为 `⟦missing:verb⟧`、`⟦ambiguous:time⟧`，同时向标准错误报告位置。第二条按消极校勘表约定，用主层、没有见证归属的唯一 lemma 推定缺失读法；表中记录 `implicit-lemma`。请依据编辑声明选择策略。积极策略是默认值。

| 状态 | 编辑解释 |
|---|---|
| explicit | 此见证由 lemma 或 reading 的直接指针或见证组指针明载。 |
| nested | 外层无归属读法由内层见证指针确定。 |
| omission | 明载归属的读法在当前读本文字层为空。 |
| missing / ambiguous | 该位置在当前分支有效，但匹配数为零或大于一。 |
| inactive | 见证未进入这个嵌套位置所在的分支，或该位置位于未选的内容中。 |
| implicit-lemma | 编辑选择了消极策略，此文本来自无显式见证的主层 lemma。 |

成功输出退出 0，`--strict` 遇到诊断仍完整输出并退出 1，文件、XML、编码方式、见证选择有误退出 2。默认模式保留诊断以便编辑继续工作。JSON 中每个 locus 有候选、组、属性、正文上下文和每见证状态；`source.sha256` 标识原文件精确字节。`path` 为 lxml 相对于根的 ElementPath，可以直接执行 `root.find(path)`。行号是 XML 开始标签所在行，变更源文件后应用新指纹重新生成报告。

### 解释范围

读取 TEI 的 text（含 front、body、back）和文件内见证声明，声明须为 internal parallel-segmentation。按文档顺序处理 lem、rdg、递归 rdgGrp、嵌套 app、带 xml:id 的 listWit 组及空读法。本工具生成便读文本，折叠 XML 空白，按 p、l、lb 等分行，保留内联拼接。choice 取 orig/sic/abbr，回退第一项；跳过 note、witDetail、del、页眉等编辑或非正文成分。gap 和无文本 g 显示有标记的占位。HTML、版面复刻和图像同步阅读超出读本交付范围。DTD、外链式校勘及 V1 的残卷起讫标记会明确报错。

### 复验与来源

```sh
python3 evidence/probe.py
python3 -m unittest discover -s tests -v
sha256sum -c evidence/release.sha256
```

[校勘方案与验收](evidence/plan.md) · [三项对照和历史样本来源](evidence/sources.md) · [真实样本矩阵](evidence/chaucer.tsv) · [可回查的 JSON](evidence/chaucer.json) · [阶段记录](evidence/iterations.md)。

### 两份见证逐处对读

`python3 variant_folio.py compare examples/chaucer.xml La Hg` 生成带 XML 定位的 JSON 对照。两列保留读法文本、归属方式与所选节点。明确的脱文算可读空值；缺失或多义归入 unresolved，只有一方走到的嵌套处分到 inactive。子层仍未确定的外层也会标明未决。这些数值计的是编码位置，嵌套处并非相互独立。真实 Chaucer 示例的 La 和 Hg 在三个位置均有差异。[示例对照表](evidence/chaucer-comparison.json)

[独立评审、修正情况与最终复验](docs/review.md)
