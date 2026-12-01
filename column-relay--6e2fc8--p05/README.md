# 跨版读报 · Column Relay

报纸的一段话可能从头版右栏接到第四版左栏。给档案员一份已经标引文章的 METS/ALTO 交付包，跨版读报可按文章 ID 抽取标题、正文和图注，并列出每段在各页上的 OCR 区域、框坐标、量度单位与行号。

## 读一篇文章

需要 Python 3.9+，只用标准库。以下命令均在本项目目录内运行。随附的 River Gazette 是自撰示范稿，METS 的结构依照公开报纸样本；英文内容刻意很短，便于逐行人工比对。

```sh
python relay.py list examples/river/issue.xml
python relay.py extract examples/river/issue.xml ferry --out /tmp/ferry-edition
cat /tmp/ferry-edition/reading.txt
cat /tmp/ferry-edition/article.txt
```

首次输出请指定尚未使用的目录。示例应找到 `ferry`、`market` 两篇文章。选择 `ferry` 后，同一个 `lead` 区域名在第一页对应 “At dawn the ferry bell”，在第四页对应 “sounded twice over the water.”。两处归于同一个逻辑段。正文随后的守钟人一句位于第四页另一处框内。

| 文件 | 用途 |
| --- | --- |
| `reading.txt` | 依逻辑分段的连续阅读版。只在相邻行的两个词元同属一段、标作 HypPart1/HypPart2 并且 SUBS_CONTENT 一致时拼合断词。 |
| `article.txt` | 人工校读。每段列出角色和 METS 分区，逐块标出文件、区域和页码，保留源 OCR 的行界。 |
| `article.json` | 机器读取。每个有序段含 `parts`；逐块保存逻辑路径、物理页标签、文件路径与 SHA-256、ALTO 页号、原始框坐标和逐行文字及词元数。每段的 `joins` 指向每次拼词前后的文件、区域、行与 String。 |
| `errors.json` | 逐条记录有问题的文章位置、文件 ID 和区域 ID。正常的同篇区域仍可校读。 |

缺块、文件缺失、同一页文件内的重复 ID 或不支持的区间引用会产生结构化诊断。进程退出码 0 表示文章导出完整；1 表示导出了标明缺口的结果；2 表示指定文章、输入或输出路径阻止了整个操作，标准错误带错误代码。已有导出目录受到保护。可直接查看[示例原文](evidence/ferry/article.txt)、[示例溯源 JSON](evidence/ferry/article.json)、[顺读版](evidence/ferry/reading.txt)和[需求、三个参照与样本来源](docs/sources.md)。

## 阅读顺序与适用输入

从 METS 1 命名空间的 LOGICAL structMap 内寻找 ARTICLE，以 `fileSec/fileGrp/file` 中的 ID 解析指针并跟随本地 `FLocat/@xlink:href`。读取单一 IDREF 的 `area/@BEGIN`；`seq` 内引用依次出现。具有完整且唯一数字 ORDER 的同级分区按 ORDER 排列，其余维持 XML 次序。同级分区之间还可混有直接指针；例如正文→图注→正文会输出依次排列的三个片段。PARAGRAPH 等逻辑分区可以包含若干页上的块。同篇各段按逻辑顺序输出，ALTO 字符串依据其所在行的原顺序读取。物理页次用于引用。框为原始 HPOS、VPOS、WIDTH、HEIGHT，量度来自 ALTO 的 MeasurementUnit。

本地 ALTO 可以带版本命名空间，也可采用已见于早期 ENMAP 的无命名空间形式。支持相对路径与公开样本所用的 `file://./` 路径。源坐标和逐字 OCR 可能有误，导出保留原文。没有显式文章索引的整版扫描、坐标裁切、外部 URL、跨期推断及全文检索均在输入范围之外。建议将未变更的交付包与输出一同保管，JSON 中两种摘要可用来确认对应版本。

## 核对真实样本与异常

```sh
python -B -m unittest discover -s tests -v
python -B verify_public.py /tmp/journal-1814 --fetch
```

第二条命令按固定 Git 提交获取一份报纸的 METS 与所需的两页 ALTO，约 0.62 MB。首次下载需要联网，之后可去掉 `--fetch` 离线复验。核验会比较三份文件的 SHA-256、五个区域的 ID、来源文件、次序、框、行数和词元数。真实样本文章 `DIVL10` 含 340 行、3,154 个 ALTO String；独立检查还确认了顺读版采用的 42 对断词及其两端 ID。可以把上面的 `extract` 输入改为 `/tmp/journal-1814/18140402_1-METS.xml DIVL10` 导出全文。[实测清单](evidence/public-collation.json) · [对照结果](evidence/public-check.json)

项目为 C 类本地档案工具，槽位 P05，负责人为本批 /root/p05。主要难点是区分同名页内 ID 与同段跨页引用，以及让不完整交付包仍保留可靠的证据位置。历史目录中的 Forkbook 编排读者选择与故事跳页；同期的纸电页码对勘处理 EPUB 版次映射；本工具的核心单元是已有逻辑文章和跨版 OCR 区域。[迭代记录](docs/iterations.md)
