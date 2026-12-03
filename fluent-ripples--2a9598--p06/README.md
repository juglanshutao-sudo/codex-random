# Fluent Ripples · 翻译变更回声

> V3 交付记录 · [独立复验与冻结源码](../_lab/batches/20261202-2a9598eba2c8/acceptance/P06.md) · [批次展页](../_lab/batches/20261202-2a9598eba2c8/index.html)

一处品牌术语改名，合并前哪些菜单和对话框值得回看？将同一语言、同一资源包的两个 FTL 快照交给本工具。它列出发生改动的字段、可能受影响的公开消息与属性，并为每个结果给出一条带文件、行、列和分支的最短引用链。输出可以保存，接手评审的人只需报告和本项目即可离线重开。

## 五分钟复现

从本项目目录运行。需要 Python 3.9 或更高版本，解析器及依赖源码随项目提供，无需安装。

```sh
python3 -B ripples.py compare examples/before examples/after
python3 -B ripples.py compare examples/before examples/after --save /tmp/ripples-review.json --message summary
python3 -B ripples.py show /tmp/ripples-review.json --side new --source=-product --message summary
python3 -ISB evidence/firefox_probe.py
python3 -ISB -m unittest discover -s tests -v
```

示例有三份 FTL。品牌从 Harbor 改成 Lighthouse，首页链接换字，账户从旧术语切到新术语。在新图里查询品牌，`summary` 引用 `welcome.title`，后者引用 `navigation.label`，该属性在 `[no]` 分支的 `menu.ftl:4:22` 引用 `-product`。同一菜单的 `.accesskey` 不会出现在这条影响链。对 `-legacy` 使用 `--side old` 可以查看删除前的调用方。[保存的报告](evidence/demo.json) · [终端输出](evidence/demo.txt)

## 同一个 UI 字段的多条解释

Firefox 的 `redirect-warning-with-popup-message` 按弹窗数选择 `[0]`、`[1]`、`*[other]`。三个分支都引用 `-brand-short-name`。若只展示一条最短路径，评审者只能看到首个分支。

`compare` 或 `show` 加上 `--paths 3`，会为每个受影响的字段计算最短引用链总数，并显示最多三条。每条链由具体引用位置组成，所以不同分支或同一行的两次引用可各有一条解释。源字段自身得到一条长度为零的链。限制范围是 1–50，计数精确到 10¹⁸，超过时显示下界；省略参数时仍展示一条稳定的见证。

```sh
python3 -ISB evidence/firefox_probe.py
python3 -ISB ripples.py show evidence/demo.json --source=-product --message summary --side new --paths 3
```

第一条命令对本地 Mozilla FTL 摘录做一次受控品牌改名，然后删除两份临时资源，重开报告。三个真实公开字段各有 2、2、3 条等长路径，输出列出七处引用。可按示例路径逐行核对。第二条命令直接在 V1 的归档上查询新功能。[真实资源及上游行号](examples/firefox/ORIGIN.md) · [七个引用位置](evidence/firefox-paths.txt)

## 输入、筛选和输出

- 每一侧可传单个 `.ftl` 或目录。目录递归读取同名空间内的文件，按路径排序。空目录代表空资源包，可评审整个包的增加或删除。多个语言或分别加载的 UI 资源包应分别比较。
- `--message welcome.title` 查询一个公开字段涉及哪些修改。`--source=-product` 查询一个直接修改影响哪些字段。可组合 `--side old|new`。字段名精确匹配，指向术语时用等号传递带连字符的名字。
- 每个变化显示源字段名、修改类型、改变的分支和左右文本，最长各 160 字符。位置采用相对路径、1 起算的 Unicode 码点行列。箭头从调用者指向其引用，箭头上的位置供编辑器定位。无箭头表示该字段本身发生修改。
- 输出按源字段分别列两版。相同长度的候选链采用稳定的字段名和引用位置顺序。结果包含可直接展示的消息值和属性；术语作为修改来源或中间步骤出现。运行时变量、函数调用和 locale 可能决定实际分支，此列表列出静态可能影响。
- `--save FILE.json` 原子保存全量比较，包括筛选前的图、前驱索引、变更字段、片段和一份 SHA-256 完整性摘要。`show` 不访问输入目录。正常比较、空结果或部分资源缺少引用时退出 0；悬空引用打印其位置。解析错误、重复定义、非法 UTF-8、路径错误、无法保存或损坏的报告退出 2。非法 UTF-8 显示旧/新资源包、相对文件路径、从零起算的原始字节位置（包含 BOM）以及解码原因。

## 工作原理

使用 Project Fluent 官方 Python 解析器的 AST。消息值、消息属性、术语、术语属性各有各的符号。按 `SelectExpression` 分开比较选择器头、默认标记、候选键和各分支的内容。分支路径如 `value/s1[other]/s1[one]`，数字指同级模式中选择器的顺序。注释、位置或仅文件迁移不会触发文本变更。保留模式内的文本空白和上游 AST 中有意义的结构差异；形状变化可同时改变多个分支路径。

分别从旧、新资源构建有向边和反向索引。以每个变化字段为起点在其存在的版本上做广度优先搜索。归档为每个可达字段保留一个前驱边，即使资源有环也会终止。查询多条路径时，从所选版本的已归档图重建所有恰好下降一层的边，逐层累加路径数；按用户上限惰性展开可见的链，跳过更长路径和环。分支间可能互斥，计数描述静态语法引用。JSON 的 `routes[side][source][message]` 是该版本 `graphs[side].edges` 的索引，移动到边的 `to` 并重复即可恢复见证；到源点时索引为 null。每个源在每一版最坏花费 O(V+E)，所有变化很多时报告也会变大。命令会收集所有可能分支，不执行应用逻辑和 Fluent 运行时插值。

## 需求、对照与边界

2026-12-02 直接阅读以下文档，并实际运行上游语法库。Firefox 审查规范明确指出一条消息引用另一条时，被引用文本的变更会影响调用上下文。项目的工作假设是，评审者可按源行回查间接引用，缩小手工浏览范围。示例显示，仅一个 `-product` 改动就跨两个文件影响三个公开字段；README 和示例提供可重现核对，不包含用户访谈或工时估计。

| 参照与实际查看方式 | 项目采用的标准 | 本项目证据及范围 |
|---|---|---|
| Firefox Fluent 评审规范，阅读 Message References、Terms 与命名空间段落 | 关注引用方上下文与同一文档的共享命名空间 | 三个文件间的 `summary` 路径可回到真实行列。重复名称报错，需按实际加载分组提供资源。[评审规范](https://firefox-source-docs.mozilla.org/l10n/fluent/review.html) |
| Project Fluent 语法指南，阅读 references；同时运行 fluent.syntax 0.19.0 | 区分术语、消息、属性、变量与引用，保留解析位置 | 官方 AST 探针及嵌套分支测试覆盖真实语法；不执行语言相关的选择和格式化。[引用指南](https://projectfluent.org/fluent/guide/references.html) · [语法库](https://projectfluent.org/python-fluent/fluent.syntax/stable/) |
| Firefox Fluent-to-Fluent 迁移文档，阅读 COPY_PATTERN、跨消息复用和重写术语实例 | 分别审查值与属性，保留重构前后调用关系 | 区分删除与新增的术语，分别显示旧、新路径。工具可支持迁移评审，迁移脚本和译文质量仍需人工核验。[迁移文档](https://firefox-source-docs.mozilla.org/l10n/migrations/fluent.html) |

Catalog Mender 处理 PO 键，Plural Bridge 处理 gettext 复数表达式。本项目的输入与核心运算是 Fluent 资源包的两版引用图。它只覆盖交给它的 FTL 资源，无法识别源代码中的动态 UI 装配，也不自动将改名字段识别为同一实体。

## 版本与来源

- V0 风险是官方 AST 能否在跨文件术语、属性和分支中保留位置。运行 `python3 -B evidence/v0_probe.py` 可复查，预期引用在第 4 行，偏移区间为 66–72。[原始输出](evidence/v0.txt)
- V1 在参考案例中比较三份旧、新文件，完成保存与重开。[11 项原始测试](evidence/v1-tests.txt)
- V2 针对独立评审 R1 补齐编码错误位置，修正版本 `f53ebc8`。含中文、emoji、BOM、CRLF 及截断尾部字节的用例分别覆盖坏文件出现在两侧的情况。[独立评审](../_lab/batches/20261202-2a9598eba2c8/reviews/replay/P06.md) · [修正输出](evidence/v2-encoding.txt)
- V3 的分层计数和有限展开在 Firefox 资源上给出七个位置。另用固定种子随机生成 60 个小型有向多重图，与穷举所有简单路径的独立计算比对。在 1,500 层、每层 2 个引用的图上测试计数上限和首条链展开。Python 3.12.14 下 18 项作者测试通过。[测试源码](tests/test_paths.py) · [原始输出](evidence/v3-tests.txt)
- 离线依赖来自 PyPI 发布 wheel，代码文件原样复制到 `vendor/`。源码版本、原包 SHA-256 和许可证见[来源记录](vendor/SOURCES.md)。
- 本项目由 `/root/p06` 负责。版本、状态和登记信息见[项目记录](project.json)。
