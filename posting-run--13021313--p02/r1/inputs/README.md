# 法语符号检索输入 · CLDR 47

这份快照让倒排表实验可以在同一份公开法语材料上复跑。**1948 个符号**各占一个文档，包含法语关键词与短名，共产生 21020 个词元，去重后有 **3992 个词**。冻结的 16 条检索覆盖通用图案、动物、食物、器物、交通和自然现象。语料来自法语本地化词典，适用于小规模词典检索，不能据此估计网页检索流量或线上查询频率。

## 来源和许可

直接下载 Unicode Consortium 官方 CLDR 47 发布标签对应提交的两份文件，保留原始字节供离线复跑。固定版本的 annotation XML 是 330181 字节。该文件开头的版权与 SPDX 标记以及原仓库许可随快照保留，衍生的词典数据沿用 Unicode-3.0。XML 只含公开发布的符号注释。检索意图由本次研究编写，未使用用户标识、查询日志、IP、会话时间或个人资料。[官方版本标签](https://github.com/unicode-org/cldr/releases/tag/release-47) · [官方法语 XML](https://github.com/unicode-org/cldr/blob/2ef784e3a4168bc2a43cd1b5b9839b6636f5899c/common/annotations/fr.xml) · [本地许可原文](upstream/LICENSE)

|输入|作用|
|---|---|
|[upstream/fr.xml](upstream/fr.xml)|官方法语 `common/annotations/fr.xml` 原件，含部分标点、修饰符和复合 emoji。上游说明 `cp` 已去除 U+FE0F。|
|[query-plan.json](query-plan.json)|查看原始注释或计算结果前写下的 16 个目标符号、选择规则和法语检索意图。|
|[docs.jsonl](docs.jsonl)|UTF-8 JSON Lines，每行一个 `{id,key,text}`，LF 行尾。|
|[vocabulary.json](vocabulary.json)|按 Unicode 码点升序排序的所有不同规范词。|
|[queries.json](queries.json)|16 个 `{id,family,terms,source}`，供 term 和双词 AND 查询使用。|
|[manifest.json](manifest.json)|上游发布标签与提交、文件字节数、SHA-256、文档顺序摘要、词表和查询规模。|

## 文档、词元与查询

1. 按 XML 文档顺序读取 `/ldml/annotations/annotation`。无 `type` 的条目提供关键词，`type="tts"` 提供短名。跳过有 `alt` 的变体、其他类型、空值和单独的继承标记 ↑↑↑。由此保留 3896 行，每个符号一个关键词字段、一个短名。这里只收录该法语文件，不合并英语回退数据和 `annotationsDerived`。
2. 用 XML 解码后的原始 `cp` 分组，按该键首次出现的先后编号 0 至 1947。文档键不做规范化。每条注释值取 XML 解码后的全部文本，剥去两端空白；按原先顺序用一个 ASCII 空格拼接为 `text`。保留关键词中的 `|`、内部空白、标点及重复。保留整个文件也意味着固定了符号的源顺序；该顺序可能带来相邻主题。
3. 在整个 `text` 上依次施加 NFC、Python `str.casefold()`、NFC，再取连续且非空的 `str.isalpha()` 字符串。重音和 œ 保留，不做词干处理、同义词替代或文档停用词过滤。空格、撇号、连字符、数字、非字母的组合字符均截断词元。例如规范输入 `ÉTOILE étoile l’œil` 的词元为 `étoile, étoile, l, œil`。词表由所有文档词元的并集产生。
4. 符号选择先于下载原文。常见概念如 😀、❤️ 与针对单一物件的 🎻、🌵 均入选。查询设计刻意覆盖不同预期词频与带重音拼写，未按命中数或性能事后筛选。每条查询依据不同官方短名构造。仅为把计划中带展示选择符的字形映射到上游键，匹配时忽略 U+FE0E/F；从上游提取的文档键始终原样保存。
5. `term` 使用短名首词。`and` 使用短名中首个实词和与首词不同的最后一个实词；排除的法语功能词固定在计划里，只作用于选词。两词不要求相邻，亦不要求顺序。比如完整原短名 `boîte aux lettres ouverte drapeau levé` 派生为 `boîte AND levé`。每条 `source` 都含符号键、文档号、字段名 `tts`、完整原文 `raw_query`、实际选词串 `query_text` 与法语意图 `intent`。这些是作者选择的公开词例。

## 离线重建和核对

在本目录运行。CPython 3.12.14 自带 Unicode 15.0.0 字符表，脚本只依赖标准库。换用不同 Unicode 表会报错，避免字符归类随解释器改变。

```sh
python3 -B rebuild.py --check
```

检查模式核验官方原文、许可证、查询计划三份冻结输入的摘要，再在内存中重建并逐字节比对四个输出。需要重新生成时，执行下列命令。

```sh
python3 -B rebuild.py --write
python3 -B rebuild.py --check
```

清单内的文档号摘要按顺序对 `[id,key]` 的紧凑 UTF-8 JSON 行求 SHA-256，每行包括末尾 LF。词典快照和生成程序不依赖网络。需要另行核实上游字节时，可按清单的固定提交 URL 下载，并比较 SHA-256。[文件清单与提交](manifest.json)
