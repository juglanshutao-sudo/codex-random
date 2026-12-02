# MO 槽位追踪器

发布包里的 gettext 翻译为何找不到？将一个 GNU MO 文件和原文交给 `mo_trail.py`，可以看到库会访问哪些磁盘槽、在哪个字节找到译文，以及描述表二分搜索是否同意。适用于手头只有已安装目录的本地化维护者。

## 运行一个查询

Python 3.10+，仅用标准库。以下命令在本目录运行。所有命令只读取输入，向标准输出写 JSON，适合重定向保存或接入已有的发布检查。

```sh
python3 mo_trail.py query examples/workbench.mo Quit
python3 mo_trail.py query examples/workbench.mo Open --context menu
python3 mo_trail.py query examples/workbench.mo file
python3 mo_trail.py query examples/workbench.mo --hex 6d656e75044f70656e
python3 mo_trail.py audit examples/workbench.mo
python3 mo_trail.py layout examples/workbench.mo
python3 -B -m unittest -v
```

样本中，`Quit` 的哈希为 363524，起槽 5，步长 8。磁盘槽 5、0、8 在字节 176、156、188，各存 4、1、6。末槽指向零起编号 5 的原文 `Quit`，译文 `Quitter` 从文件字节 373 起，占 7 字节。二分搜索依次访问编号 4、6、5。[完整查询 JSON](evidence/v1-query.json)

同一样本的 `Open` 返回 `Ouvrir`，带 `menu` 上下文则返回 `Ouvrir le menu`。查询单数 `file` 会看到原文两段和 `fichier`、`fichiers` 两个译形。工具显示文件中的全部译形，调用方可另行应用其复数规则。空串 `''` 返回元数据。文件声明的 MIME 字符集决定文字输入如何编码；也可通过 `--hex` 直接传入完整字节键。

| 命令 | 可观察结果 |
| --- | --- |
| `query` | 两条查询路径、选择的方法、命中描述符与字符串的实际偏移、文本与十六进制。无可用哈希表时选择二分，`agree` 为 null。 |
| `audit` | 以每条物理原文为真值检查两条索引的可达性，报告指针越界、同槽值重复、乱序、提前遇空、探测循环等问题，并列出访问次数分布。 |
| `layout` | 按 GNU 写入器的描述表顺序和磁盘实际容量重新插入，逐槽比较，给出阻挡最久的原文与每步当时占位者。`--limit N` 控制差异示例数，差异总数始终完整。 |

退出码 0 表示成功，1 表示查询缺失，2 表示输入或格式错误，3 表示两查找不一致、审计发现异常，或构建重放遇到不可插入项。另一种插入顺序可以形成同样可用的表，因此 `layout` 的 `different` 单独报告，退出 0；可用性由 `audit` 核验。所有文件偏移和描述符编号从 0 起算，哈希槽内的非零单词从 1 起算。

## 磁盘布局与复现

MO 的七个 32 位头字段给出魔数、修订号、条目数、两张描述表和散列表的位置与容量。大小端魔数决定后续数值的字节序。每个描述符保存字节长度和偏移，尾端须有 NUL。比较键截在原文的首个 NUL，上下文分隔符 04 保留。哈希路径的起点、步长分别为 `h % S` 与 `1 + h % (S-2)`；经过 `S/gcd(步长,S)` 个不同槽仍无结果即形成循环。二分总在文件中的原次序运行。读入不会重排原文，因此仍能定位发布文件本身的构建问题。

| 阶段 | 实测变化 |
| --- | --- |
| V0 | 从 Debian 的法语 libsecret.mo 独立读出 11 条原文和 17 个槽。逐个复算槽号并对照 Python gettext 译文，出现 2 条两步碰撞和 1 条三步碰撞。[脚本](evidence/v0_probe.py) · [原始结果](evidence/v0-real.json) |
| V1 | 完成双端序、哈希与二分对拍、损坏指针诊断；6 项测试通过。样本使用手工槽表，可独立校验算法。[V1 审计](evidence/v1-audit.json) |
| V2 | P08 找到 MIME 的扩展参数 x-charset 被误读并使 café 查询缺失。改为 MIME 参数解析并加入折行与引号用例。其三种独立复验通过。[复验记录](reviews/p08.md) |
| V3 | V1 能报告碰撞的次数；V3 还原每个插入占位者，并检验构建表的每一个字。对 GTK 3 法语目录的 1,697 条记录重放，2,267 个槽全部相同；最费时的是上下文 printing option 中的 Resolution，经历 25 槽。另测有效的替代插入次序，3 个槽不同，审计仍通过。[GTK 完整重放](evidence/v3-gtk-layout.json) · [小目录重放](evidence/v3-layout.json) |

在具有 `fr_FR.UTF-8` 及法语 libsecret、gst-plugins-base-1.0、vte-2.91、gtk30 目录的 GNU/Linux 系统上，可运行额外的原生对拍。该脚本仅向系统 gettext 库传递已安装的发布目录及附带的正常合成样本。用 Python gettext 和 GNU libc 2.41 分别调用原文、上下文、单复数及缺失查询，逐项断言结果。三种自建布局及四个发行目录共通过 1,945 次单数、20 次带数量及 7 次缺失查询，其中涉及 825 个上下文键。[对拍脚本](evidence/oracles.py) · [各目录版本指纹与计数](evidence/oracles.json)

```sh
python3 -B evidence/v0_probe.py
python3 -B evidence/oracles.py
python3 mo_trail.py layout /usr/share/locale/fr/LC_MESSAGES/gtk30.mo
```

## 需求与参照

GNU 的发行流程用 msgfmt 编译发布目录，msgunfmt 可还原文本；构建方还能选择端序和省略散列表。根据这个公开流程，本项目选择解答维护者拿到二进制后的查询定位问题。依据来自工具文档和本机发行目录的实测，未采集用户访谈。[GNU gettext 手册，第 11 章](https://www.gnu.org/software/gettext/manual/gettext.html#Producing-Binary-MO-Files)

| 实际查阅、运行的参照 | 由此检验的能力 |
| --- | --- |
| GNU gettext，阅读 write-mo.c 的排序、建表和一基索引写入 | 用实际容量重放构建并逐槽核对；有效替代布局单列。[GNU 写表源码](https://github.com/autotools-mirror/gettext/blob/master/gettext-tools/src/write-mo.c) |
| GNU libc，阅读 dcigettext.c 的哈希及二分分支和 hash-string.c；实际调用本机 dgettext、dngettext | 结果与原生库逐项对拍，探测步骤根据源码模型给出。[查找源码](https://codebrowser.dev/glibc/glibc/intl/dcigettext.c.html) · [哈希源码](https://codebrowser.dev/glibc/glibc/intl/hash-string.c.html) |
| CPython 3.12.14，阅读并运行 GNUTranslations 的解析与 gettext、pgettext、ngettext | 用独立构造的解码字典对照字符、上下文与复数；CPython 无需读取磁盘哈希即可对拍。[标准库文档](https://docs.python.org/3.12/library/gettext.html#the-gnutranslations-class) |

范围为普通 GNU MO 修订 0.0。会拒绝含运行时系统片段的 0.1 等修订，错误信息指出版本。当前读取整文件，针对极大或排列异常的表，全录审计与构建重放的最坏探测量可达条目数乘槽数。报告的成本单位是访问次数。完整十六进制可核对原字节；未知字符集可用 `--hex` 查询，文本视图尝试显示可读 ASCII。

负责人 P07。代码、手工槽表、发行目录以外的样本与测试均为本项目原创；参考实现未复制。GNU gettext 写入器采用 GPL-3.0-or-later，glibc 的 intl 部分采用 LGPL-2.1-or-later，CPython 采用 PSF License。发行目录留在原系统，本项目只保存目录指纹、访问路径和实验记录。主入口是 [mo_trail.py](mo_trail.py)，样本可由 [生成器](examples/make_catalog.py) 用标准库重建。

V1、V2 实际受审主程序的逐字节版本分别保存在 [V1 源码快照](evidence/versions/v1.py.gz) 和 [V2 源码快照](evidence/versions/v2.py.gz)，解压后的 SHA-256 见独审记录。
