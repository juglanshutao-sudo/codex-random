# 引文归址 · Source Citation Witness

复现论文时，手头的源码是否仍是作者引用的那一版？用本地导出目录和一条 SWHID 核对目录锚点、路径、文件内容及行段。回执保留观察到的对象 ID 和逐行摘录，可随复现记录保存。运行全程离线。

## 演示

在本项目目录，使用 POSIX 系统和 Python 3.8 以上版本。示例源码计算中位数，引文指向异常处理与取中点所在的第 6–8 行。目录根应与引文的目录锚对应。

```sh
python3 -B witness.py example/source "$(cat example/citation.txt)" > /tmp/citation-receipt.json
python3 -m json.tool --no-ensure-ascii /tmp/citation-receipt.json
```

成功时 `verdict` 为 `verified`，第 7 行含有 `raise ValueError("样本为空")`。示例的两项声明由 Git 独立生成，完整导出保存在 [example/receipt.json](example/receipt.json)。自有引文也请用引号包围，回执保存到输入树外。目录内每个文件（含隐藏文件和未跟踪文件）都会改变目录锚。

| 回执字段 | 判断依据 | 一个典型的复现结果 |
|---|---|---|
| anchor | 根目录重算 dir 与声明相同 | 改执行位后仅目录不符 |
| path | 指定字节路径在本地树中定位到内容 | 文件搬移后报告 missing |
| content | 该路径对应的 blob 与声明相同 | matching_paths 列出本树中持有声明内容的所有路径 |
| lines | 对该路径实际内容做 UTF-8 解码，用 LF 分行，核对两端并摘录 | 哈希正确仍可能 out_of_bounds |

`lines.valid` 只说明行段在观察到的文件中存在。当内容不同，摘录仍来源于本地文件。退出码 0 表示四项本地条件均满足且附加声明适用、语法合规，1 表示可扫描但引文存在差异或无效声明，2 表示输入或对象类型阻止核对。诊断也从标准输出返回 JSON。

## 对象与边界

目录按原始文件名字节排序，排序时目录名末尾临时加斜杠。模式、原始名称、NUL 和 20 字节子对象摘要组成目录条目。常规文件中任一执行位设置时编码为 100755，符号链接以链接文本计算 blob，空目录也参与哈希。逐层使用 POSIX 目录描述符，打开子目录或常规文件时设置 O_NOFOLLOW。若引文经过中间软链接，path 返回 symlink_component；末端软链接只能核对链接文本本身。同一文件描述符读出的字节同时用于内容哈希和摘录。

输入采用带 dir 锚、绝对资源 path、lines 的 cnt 引文。路径开头的 / 指目录锚的根。非 UTF-8 名称和分号可用百分号编码。行号从 1 开始，两端都包含；单个行号也有效。末尾无 LF 的最后一段计为一行，末尾 LF 后无需虚设一行，CR 原样进入摘录。扫描目标文件时同时计算哈希、增量验证完整 UTF-8、统计 LF，并且只保留引文选中的字节。UTF-8 解码失败或含 NUL 时分别报告 non_utf8、binary_nul，即使问题发生在请求行段之后。选中行段最多 1 MiB 原始字节（含行尾）及 4096 行；超过任一限制时回执保留实际行数、所选字节数、内容与锚判定，并给出 excerpt_limit。整份目标文件可大于上述限制。

回执的 local_verdict 只汇总四项本地核对。declarations 原样保存 origin 和 visit。origin 需为绝对 URI，visit 需为快照类型的 core SWHID 且伴随有效 origin。两者语法合规时标记 unverified_declaration，工具未向服务器求证。格式错误分别标记 invalid_uri 或 invalid_snapshot_id；合法快照缺 origin 时标记 ignored_without_origin，origin 无效时标记 invalid_origin_context。这些情况仍给出完整本地结果，整体 verdict 为 unverified，退出 1。rev、rel、snp 锚、bytes 限定符与特殊设备有单独诊断。工具采用论文引文核对所需的明确子集。规范 1.2 §6.3.4 的示例在 cnt 上使用 path，同节末句措辞与示例冲突；本工具按示例核对显式给定的路径。目录中含 .git 或 .gitmodules 时请查看诊断，后者按可能含子模块拒绝。源树导出时若已丢失 gitlink 元数据，本地无法识别该条目的原始提交。请用静止的导出树核对；文件及目录读前后检查能够发现部分并发变动，整树没有事务性快照。SHA-1 对象标识按标准重算，归档存在性、发布者身份与论文出处需另外查证。

## 验证

仅独立基线与测试需要 Git 2.29+。

```sh
python3 -B v0_oracle.py
python3 -B verify.py
python3 -B verify_claims.py
python3 -B verify_stream.py
```

测试会在临时目录生成并清理可变夹具。基线包含 fan/ 与 fan.c 的排序、可执行文件与软链接，分别调用 hash-object、write-tree、ls-tree。Git 索引忽略空目录，故另行对照 [空目录 SWHID](https://archive.softwareheritage.org/browse/directory/4b825dc642cb6eb9a060e54bf8d69288fbee4904/) 及 Git mktree 的显式空子目录。端到端验证重开发布回执、区分修改字节/位置/模式/行号、覆盖非 UTF-8 路径、链接及二进制诊断。原始运行输出保存在 [evidence/v0.txt](evidence/v0.txt) 与 [evidence/v1.txt](evidence/v1.txt)。

## 大文件摘录实例

运行 `python3 -B verify_stream.py` 会生成 33,816,593 字节的导出，在末尾放置跨读取块的 UTF-8 字符和没有换行符的最后一行，然后用 Git 独立生成引文。V2 对相同文件返回 text_size_limit。V3 核实第 32770–32771 行并保留末尾 CR，单文件核对的 Python 分配峰值为 535,523 字节（本机 tracemalloc 计数，整进程占用另计）。选择第 32772 行则报告越界；选取前 1025 行得到 1,049,600 字节的超限诊断。这些示例覆盖了有效、越界、摘录过长和末尾损坏四种情况。[实测输出](evidence/v3-stream.txt)

## 需求与参照

Software Heritage 的引用教程说明如何把软件归档与论文中的代码片段关联起来。复现者收到本地副本后，本项目提供逐项核对和失败回执。[归档与引用指南](https://www.softwareheritage.org/how-to-archive-reference-code/)

- 核心标识符规范给出 blob 和 tree 的字节结构、模式和排序规则。[SWHID core](https://www.swhid.org/specification/v1.1/5.Core_identifiers/)
- 限定标识符规范给出 anchor、path、lines 等上下文与片段的含义。[SWHID qualified](https://www.swhid.org/specification/v1.2/6.Qualified_identifiers/)
- Git 的树展示命令用于核对测试夹具中的真实模式、顺序和对象 ID。[git ls-tree](https://git-scm.com/docs/git-ls-tree)
- swh identify 支持本地对象识别。本项目把目录和目标文件的识别结果绑定到同一条引文，保留行段与错误分量。[swh identify](https://github.com/SoftwareHeritage/swh-model/blob/731ffbf755330a048a02612c19db5188da9188c5/swh/model/cli.py#L64-L107)

同仓 leaf-delta 比较两棵树的改动，bag-witness 检查 BagIt 清单。这里的输入是文献引文及其本地见证树。项目源码、测试夹具与中文中位数示例均为本次原创。规范和 Git 文档只作为参照链接；执行基线会调用本机已有 Git，交付不含 Git 或 Software Heritage 的代码与数据。
