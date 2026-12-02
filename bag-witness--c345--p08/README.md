# 馆藏封包验收 · Bag Witness

馆员收到已经解包的 BagIt 交接目录后，可在启动入库前核对内容，保留逐路径报告，并向移交方指出需要重新导出的文件。先体验完整的教学馆藏包：

```sh
python3 witness.py fixtures/folio
```

输出为「验收通过」，两件载荷合计 129 字节，九条摘要一致。第二个包的目录表、说明和一份清单有改动。用下面的命令查看退回依据并复现测试：

```sh
python3 witness.py fixtures/incoming
python3 witness.py --json fixtures/incoming > /tmp/bag-hold.json
python3 verify.py
```

第一、二条命令都应返回 1。生产使用时将参数换成包含 `bagit.txt` 的已解包目录，在包外保存报告，以免改变待验内容。退出码 0 表示通过本工具的本地交接规则，1 表示暂缓接收（含无法读取或超出支持范围），2 表示命令参数错误。

## 读懂一份验收记录

`fixtures/incoming` 的载荷总量仍然是 129 字节。仅检查件数和大小会漏掉目录表中等长的 “paper” → “linen” 修改。两份载荷清单都检出目录表的摘要变动，SHA-512 清单还漏列一张图版。标签清单揭示说明文件和 SHA-512 清单本身已变动，共五项发现。交接双方可以按报告所指清单和行号比对原始导出；验收器只读打开包内对象。[原始扣留报告](evidence/hold.json) · [完整包报告](evidence/intact.json)

| 报告内容 | 用途 |
| --- | --- |
| `file-missing` / `unlisted-payload` | 前者指清单列有、目录内缺失；后者指已收到但该份清单漏列。 |
| `digest-mismatch` | 查 `path`、`manifest`、`line`、算法及声明与实测的十六进制摘要。 |
| `unlisted-manifest` / `duplicate-path` | 找到没有被标签清单保护的载荷清单，或同一清单中重复的路径。 |
| `checks_matched` / `files_hashed` | 第一项按摘要条数，第二项按文件的相对路径计数。标签文件可能也被哈希。 |

## 工作方式与支持范围

1. 枚举包内普通文件与目录。每份载荷清单独立覆盖 `data/` 的全部文件。标签清单可选；存在时每份均应列出全部载荷清单。其他标签文件按声明复核，允许额外的普通标签文件。空的载荷目录可配空清单。
2. 从清单文件名识别 SHA-256、SHA-512、SHA-1 或 MD5。每个被列出的文件以 1 MiB 分块读取，一次读取更新其涉及的全部算法。摘要使用原始字节；清单路径支持空格、UTF-8，以及 RFC 8493 的 `%25`、`%0A`、`%0D` 单次解码。
3. 接受 BagIt 1.0、UTF-8 文本标签和已完整落地的本地目录。在 POSIX 区分大小写的文件系统上按实际名字精确匹配，打开路径的每一级均禁止跟随符号链接。特殊文件、含点段或反斜杠的路径、其他编码和含 `fetch.txt` 的包转人工复核。支持 `bag-info.txt` 的续行及可选 Payload-Oxum 件数和字节核对。
4. 为稳定运行，限制为 50,000 个目录项、64 层目录、每份需解析的标签 8 MiB、每条清单记录 16,384 个字符、全部清单共 100,000 行。超限即暂缓。报告最多展示 500 项问题并计数省略项。总耗时与需要读取的实际字节数有关。验收期间应冻结输入；读取时会检查文件身份和变动，整个目录的原子快照由存储系统提供。

这是限定范围的本地完整性验收工具。包内摘要无法鉴别移交者身份或发现文件和全部相关摘要被同步重写。可选的机构元数据约束、跨平台文件名等价性，以及自定义 BagIt Profile 的合规审查，需由接收机构另行定义。

## 真实工作流与对照

Archivematica 1.18 的操作手册要求工作人员按转入材料在 Transfer 页选择解包或压缩包，示例包含保存在 data/ 的三个对象和 SHA-512 清单。这里聚焦入库前的离线复核，双清单漏列或标签被改写时，馆员可将可复现的证据随交接单返回。Archivematica 还承担转入、索引与存储。[Archivematica 的袋装移交说明](https://www.archivematica.org/en/docs/archivematica-1.18/user-manual/transfer/bags/)

| 参照 | 追赶的能力与当前差距 |
| --- | --- |
| [美国国会图书馆 bagit-python](https://github.com/LibraryOfCongress/bagit-python) | 参考命令行验证与多算法清单；本工具增加可冻结的 JSON 接收回执，建包、修改和通用 Python Bag API 留给完整实现。 |
| [美国国会图书馆 bagit-java](https://github.com/LibraryOfCongress/bagit-java) | 借鉴将建包、载荷完整性和校验区分为明确操作的库设计。本工具仅提供本地 1.0 接收入口，该库还提供跨版本集成能力和自定义处理示例。 |
| [Archivematica 转入流程](https://www.archivematica.org/en/docs/archivematica-1.18/user-manual/transfer/bags/) | 追赶接收岗位可判断和定位失败的工作流。本工具以只读目录和退出码工作，未接入 Dashboard、压缩包或后续保存微服务。 |

验收语义依据 RFC 8493 §§2.1.3、2.2.1、2.3、3。测试中的图像加 OCR 双文件样本采用 §4.1 的目录结构和 MD5，以可核对的原创演示字节替代规范省略的文件内容。[RFC 8493](https://www.rfc-editor.org/rfc/rfc8493.html)

## 复现、工具与授权

在 Linux 与 CPython 3.12.14 上实测，只依赖 Python 标准库。固定样本的初次摘要由 GNU coreutils 的 sha256sum 和 sha512sum 从文件字节独立产生。两个目录及其清单均已提交，复验不会重写或重新签署样本。[测试入口](verify.py) · [阶段记录](evidence/stages.md) · [原始测试输出](evidence/verification.txt)

本目录的原创程序、教学馆藏数据、测试和文字使用 MIT 许可。三个对照项目、规范及外部文档沿用各自许可，本目录仅提供链接和概述。[MIT 许可证](LICENSE)

## 跨工具复核一件真实馆藏图像

V2 修复不区分大小写的 Payload-Oxum 重复声明，报告保留首次与重复声明的行号，即使两值都正确也会暂缓接收。可重复的普通标识符仍按规范读取。

V3 用国会图书馆的 bagit-python 在此环境中从其测试集的真实公有领域图像制作了双摘要包，并用该实现重新验证。执行 `python3 witness.py fixtures/loc-reference --checks` 得到包括通过项目在内的逐项回执，可根据行号找回每条声明和实测摘要。回执只列确实计算的摘要，漏列和缺件保存在 findings 中。项目自带核验再逐条独立计算各文件摘要。[原始图像与公有领域标记](https://github.com/LibraryOfCongress/bagit-python/tree/4bd2713cedbe1f8e634567c20ef0dded9622011d/test-data) · [馆藏原件](https://www.flickr.com/photos/library_of_congress/2478433644/) · [回执](evidence/loc-checks.json) · [参照运行记录](evidence/reference-interop.txt)

此图像依上游标注为公有领域。参照实现不属于工具运行依赖。用上游提交 4bd2713c 安装 bagit，再运行 `python3 evidence/reference-check.py verify fixtures/loc-reference` 可复验。create 操作仅适用于新建的专用目录，会将其原有内容转换成包。

[独立初审、修正与冻结版本复验](review/README.md)
