# BIM 两轮协调议程

把两轮 BCF-XML 3.0 导出交给协调员，生成中文会议议程 `agenda.md` 和逐项证据 `changes.json`。在变更表里可以看到谁接手了议题、原始状态如何变动、哪条已有评论被修订，以及哪个视点文件需要补传。

## 从项目目录运行

需要 Python 3.10 或更新版本。以下命令全部在本地运行，仅使用 Python 标准库。

```sh
python3 examples/make_demo.py demo
python3 -m bcf_rounds demo/round-1.bcf demo/round-2.bcf --out meeting
python3 -m bcf_rounds demo/round-1.bcf demo/round-2.bcf --owner lin@example.org --out lin-meeting
python3 verify.py
```

自己的两个包可以使用任意文件名，第一份为旧轮。可在虚拟环境中运行 `python3 -m pip install .` 安装同参数的 `bcf-rounds` 命令。以源码执行无需安装。示例生成器需要两个未被占用的示例文件名。

输出目录须为新路径，相同参数和内容可以向同一结果目录重跑。若已有结果不同，请另取目录名。命令成功返回 0，输入或输出错误返回 2，错误信息写入标准错误。缺失的视点、截图或评论引用会进入报告，便于带到会议讨论。

## 议程如何读

示例的旧轮有 A、B 两个同名议题，新轮有 A、C 两个议题。完整结果有 8 项变化和 1 项待核查引用。

| 议题 | 会上核对的变化 |
| --- | --- |
| A（GUID 尾号 1） | 标题改为“三层竖井管底净高”，负责人从 lin 改派至 xu，状态改为“待复核”。原评论有修订，既有视点的文件内容变了，另有一条新出现的视点记录。 |
| B（尾号 2） | 仅见旧包。向导出方确认范围后再决定是否跟进。 |
| C（尾号 3） | 仅见新包。它沿用了 B 的标题，另占一条议程。 |
| 待核查 | 新包声明了 A 的 `detail.bcfv`，文件缺失。 |

负责人筛选按完整值匹配，忽略大小写。改派前和改派后的负责人都能查到该议题。每条议程给出 Topic GUID 及两轮的 ZIP 内路径。关闭与重开的判读依赖本团队的状态词表。导出方若重建 GUID，两轮记录将分别以“仅见旧包”和“仅见新包”呈现。

## 证据格式

`changes.json` 有 `format_version: 1`、输入路径、筛选条件、议题计数，以及三个便于复查的字段。

- `topics` 给出每个有变化或待核查引用的 Topic GUID 及两轮上下文。旧、新议题总数按完整输入统计，`selected_topic_count` 按筛选后的 GUID 并集统计。
- `changes` 中每行包含 `kind`、`topic_guid`、`entity_guid`、`field`、`old`、`new`、`old_markup` 和 `new_markup`。同一评论以 Comment GUID 匹配，正文、作者、日期、修订信息和关联视点一并保留。议题仅见一轮时，存在侧保存完整的已读取记录，缺席侧为 JSON `null`。
- `findings` 按出现问题的轮次记录 `file_missing` 和 `comment_viewpoint_unresolved`，附引用值和来源。路径变更、文件可用性变更、文件字节内容变更分别使用 `file_reference_changed`、`file_availability_changed`、`file_content_changed`。路径更名时可从两侧 SHA-256 值核对是否也发生了内容变化。

工具按 XML 中的 GUID 关联议题、评论和视点。显示编号、索引、ZIP 条目排列和目录改名不参与匹配。同一包内重复的同类 GUID 会中止比较，错误中列出两处定位。读取器从根目录 `bcf.version` 确认 `VersionId="3.0"`，按源状态字面值比较；只读取一级议题目录中的 `markup.bcf` 以及被声明的视点和截图。文件哈希比较原始字节，重新排版的视点 XML 也会触发内容变化。优先级、标签、IFC 模型及几何语义不在此议程的比较字段内。单个标记 XML 上限 16 MiB，单个被引用的文件上限 256 MiB。它只读输入 ZIP，不解压到磁盘。

## 复核范围

`python3 verify.py` 运行标准库 unittest。夹具使用真实的 DEFLATE ZIP、UTF-8 XML 和视点文件。测试覆盖精确八行变化、同名异 GUID、改派前后筛选、评论与视点重复定位、悬空引用、持续缺件与补件、视点/截图路径更名、非法版本、ZIP 错误、Markdown 特殊字符及 CLI 重跑。

可另外下载 buildingSMART 固定版本的公开样例并检查其 Topic、Comment、Viewpoint GUID、文件与截图的引用及自比较结果。下载只用于这项可选复核。

```sh
curl -fL 'https://raw.githubusercontent.com/buildingSMART/BCF-XML/bc48611d0d7a1587f028a2b69677a1aafd5cd0a8/Test%20Cases/v3.0/Markup/Document%20Reference%20External/document%20reference%20external.bcf' -o official.bcf
python3 verify.py --reference official.bcf
```

[BCF-XML 3.0 技术说明](https://github.com/buildingSMART/BCF-XML/blob/release_3_0/Documentation/README.md) · [官方公开样例](https://github.com/buildingSMART/BCF-XML/tree/release_3_0/Test%20Cases/v3.0/Markup/Document%20Reference%20External)

### 错位导出的恢复

若错误中出现 `expected topic-folder/markup.bcf`，按提示打开对应包，核对原 ZIP 条目。请从导出工具重新生成每个议题各占一级目录、目录内有 `markup.bcf` 的包，再用同一命令重试。比较失败时不会发布新议程。合法的零议题导出仍可与上一轮比较。

## 从议程逐行回查原包

变化行编号为 C1、C2 等，待核查引用编号为 F1、F2 等。以下命令用仓内的两个官方原包复核同一议题在两个历史版本中的附件变化，运行全程离线。

```sh
python3 -m bcf_rounds examples/buildingSMART/assignment-before.bcf examples/buildingSMART/assignment-after.bcf --out official-agenda
python3 -m bcf_rounds.trace official-agenda/changes.json C2
python3 verify.py
```

C1 对应视点文件，C2 对应截图。回查会重新打开两份 ZIP，核对该行的旧值、新值、GUID、来源路径及相应附件的 SHA-256。要直接查看附件，打开对应 ZIP，按 `evidence.old.path` 或 `evidence.new.path` 定位。要查评论或负责人，打开 `old_markup` 或 `new_markup`，在其中查找 `topic_guid` 和相应的 `entity_guid`。[样例来源、授权及实测数据](examples/buildingSMART/SOURCES.md)

默认从生成议程时的工作目录运行。若输入包已归档或更名，在回查命令末尾追加 `--old 归档/旧轮.bcf --new 归档/新轮.bcf`。证据不匹配返回 2，可纠正包的顺序、恢复原版本，或为新的导出批次生成另一份议程。成功表示选定的这行可由当前两包复现。

遇到疑似撤回的评论或消失的议题时，回查先核对该记录在哪一轮可见，再到存在侧标记文件查原文，并向导出方确认筛选范围。是否由作者撤回需要另外确认。仅见新包的记录同样保留新轮标识。合成用例覆盖同题改名、改派、目录改名、丢题、旧评论消失、新评论出现，及 ZIP 归档更名后回查。

V2 复验入口为 `python3 -m unittest discover -s tests -p test_rounds.py -v`。V3 的 `python3 verify.py` 同时执行前述 15 项和新增两项集成测试，后者会核对上游 Git blob、真实 ZIP 内的 XML 和附件，实跑 CLI 回查、错包退出与纠正后重试。
