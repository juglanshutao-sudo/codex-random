# Leaf Delta · 目录版本交接单

档案员收到编目后的第二版馆藏目录时，需要回答具体的问题。哪张图版改了编号？哪个底片袋整袋移动？新展签使用的文字原先有几份？Leaf Delta 为每一版目录生成可单独保存的内容清单。两块盘分时到场也能比较。报告列出相对路径、对象种类及匹配证据，支持人工复核和程序读取。

示例中，旧展签消失、新展签出现，恒温库还留有一张相同展签。两版里相同内容各有两份，这组候选列为 `ambiguous`。图版内容在两版各出现一次，列为 `move`，表示唯一精确匹配。两次状态观察无法证明操作人员实际执行过重命名。[查看馆藏样例报告](examples/difference.txt)

## 运行

在 Linux 或其他提供目录文件描述符、`O_NOFOLLOW` 的 POSIX 系统上使用 Python 3.10+。实测 Linux、Python 3.12.14。全部运行依赖来自标准库。

```sh
python3 leafdelta.py diff examples/intake.json examples/catalogued.json
python3 leafdelta.py diff examples/intake.json examples/catalogued.json --json
python3 leafdelta.py scan /path/to/intake intake.json
python3 leafdelta.py scan /path/to/catalogued catalogued.json
python3 leafdelta.py diff intake.json catalogued.json > handoff.txt
```

快照输出放在源目录外，父目录须已存在。默认仅创建新清单。写入既有路径会以 2 退出，原文件和符号链接均保留。明确更新使用 `python3 leafdelta.py scan /path/to/catalogued catalogued.json --replace`，此时原子替换目标目录项；目标是符号链接时，其指向的文件保持原样。两个普通扫描同时发布到同一新路径，只有一个成功。两个都显式替换时，最后一次原子替换决定最终版本。文件系统须支持同目录硬链接才能以默认方式发布。scan 成功打印完整根摘要。diff 有无差异均返回 0，输入、I/O 或格式错误返回 2。样例的两份快照及两种报告可独立重建：

```sh
work=$(mktemp -d)
python3 -B tools/specimen.py "$work"
diff -r examples "$work"
python3 -B -m unittest discover -s tests -v
```

## 接收方核验

发件方将 scan 输出的一行根摘要另存到可信交接记录。接收方从该记录取得摘要，可先验清单，再挂载实体目录核对。下列命令第一行只需随附样例，第二行的路径应换成待验的馆藏目录。

```sh
python3 leafdelta.py verify examples/intake.json --root 0269bda913a029891d957498ea75b82b610709d7317ad6bcf021b42c194e5cc8
python3 leafdelta.py verify intake.json --root "$(cat trusted-root.txt)" --tree /mnt/intake --json
python3 -B tools/verify_handoff.py
```

`--root` 和 `--tree` 至少给一项。核验先检查清单的完整性，再比较另存根摘要，最后才扫描现场目录。仅给 `--tree` 可以查现场变化，来源身份仍需可信交接记录。根摘要是 scan 打印的根对象标识，直接对整个 JSON 文件运行 sha256sum 得到的是清单文件字节摘要。

| verify 退出码 | 状态 | 接收方看到的证据 |
|---:|---|---|
| 0 | `verified` | 所请求的检查一致，列出已经比较的完整摘要。 |
| 1 | `tree_changed` | 完整现场扫描成功，根摘要改变；给出按路径分量排序的第一处差异、种类和两侧摘要、大小或链接目标。新增或消失的整棵目录以目录入口报告。 |
| 2 | `invalid_request` / `snapshot_unreadable` | 缺参数、摘要格式错误或清单无法读取。 |
| 3 | `root_mismatch` | 清单内部有效，但与单独保存的可信摘要不同。 |
| 4 | `invalid_snapshot` | 清单 JSON、对象结构、引用或对象摘要无效。 |
| 5 | `scan_failed` | 现场目录读不到、含不支持的类型或在扫描期间变化。现场差异不能由本次扫描确定。 |

核验结果默认写到标准输出。`--json` 返回 `leaf-delta/verification-1` 对象。需要所有移动与重复候选时，将现场树扫描到新文件，使用 diff 比较两份清单。[交接实录](evidence/verification-handoff.txt)

## 如何读报告

| 事件 | 判定和复核线索 |
|---|---|
| `modified`、`type_changed` | 同一路径更换内容或种类；链接列出两版目标。整树换成文件时以类型变化概括该路径。 |
| `move` | 未配对的旧、新路径持有同一对象，且全树均恰有一份。完整目录移动归为一行。 |
| `ambiguous` | 未配对的两侧均存在相同对象，至少一侧有多份；列出变化候选及全树出现次数，保留所有配对可能性。 |
| `duplicate_added`、`duplicate_removed` | 仅一侧出现未配对路径，另一版已含该对象，且全树该内容的份数沿相应方向变化。不能据此定位复制来源。 |
| `matching_added`、`matching_removed` | 路径单侧出现且另一版存在同内容，但没有相应的净份数增减。常见于原路径已被新内容覆盖。 |
| `added`、`removed` | 全树另一版均无此对象。新建或消失的目录会继续展开，方便发现跨层移动与内容变更。 |

JSON 的路径数组允许一对多及多对多。相同内容的独立新增或删除也可合为一组。一行按两侧各自的相对路径确定范围。目录移动或重复目录事件覆盖该目录的整个子树；目录下先改内容再改名会按实际可匹配的成员列出。报告将同路径匹配放在首位，路径互换会显示两项内容变更。

## 快照怎样生成

- 普通文件分块计算 SHA-256；对象记录文件字节数与内容摘要。符号链接保存链接文本，允许悬空目标。空目录也有独立记录。
- 目录按 Unicode 码点排序，将每个名称及子对象摘要写入目录对象。对象标识为 SHA-256，输入是字节串 `leaf-delta/object-1`、零字节和紧凑 UTF-8 JSON（键升序，无空格）。同内容子树只存一份。快照使用 `leaf-delta/snapshot-1` 格式；根路径、机器、时间戳、inode 都不参与版本身份。
- 读取每份清单时核对对象摘要、名称、孩子、可达性和版本；沿唯一对象的有向无环图汇总全树路径出现次数。对同路径子树的差异遍历遇到同摘要即停止。未配对目录按高度从大到小匹配，整袋移动无需展开成员。
- 全量扫描读取所有普通文件；独立读取 JSON 快照也需要解析并验证整个对象表。报告中 `paired_nodes` 和 `skipped_subtrees` 只衡量后续同路径比较阶段。内存保存唯一对象表，扫描时还保存逐路径状态。深度上限 256、含根最多 100 万个路径。
- 扫描通过目录文件描述符遍历，读取前后核对设备、inode、类型、长度、mtime/ctime；文件打开后再次核对身份，最后复查整树元数据。活跃写入场景可使用存储系统冻结的快照作为输入。分两遍复核仍留有最后检查之后发生写入的窗口。

## 使用边界

清单记录有效 UTF-8 名称和链接文本，按原始 Unicode 序列区分，不执行归一化或大小写折叠。非 UTF-8 路径、套接字、设备和 FIFO 会让扫描报错。权限位、所有者、修改时间、xattr、硬链接拓扑与稀疏区分布不纳入差异。快照只有目录、链接及摘要，恢复正文需要另存原文件。摘要提供内部一致性，来源可信度取决于保存可信根摘要或签名的外部流程。文本输出用引号和转义表示换行等控制字符。Windows、网络文件系统一致性及异常断电后的目录落盘行为未经验证。

## 需求与实测对照

BagIt RFC 8493 的传输、载荷清单和完整性检查说明了馆藏交接中可核对内容身份的需求。这里的馆藏文件和变动由项目合成，用户价值判断基于这一公开工作流程；本工具使用独立快照格式。[RFC 8493](https://www.rfc-editor.org/rfc/rfc8493)

以下三项在同一馆藏样例实际运行，版本、命令、输出及返回码可查。[原始记录](evidence/reference-tools.txt) · [复现实验](tools/compare_refs.py)

| 参照 | 观察与设计取舍 |
|---|---|
| Git 2.56.1 | `diff --no-index -M100% --name-status` 把两张同内容展签标为 R100，将底片袋展开为两项文件移动；适合以文件为单位查看版本。Leaf Delta 用全树份数保留展签歧义，目录精确移动只列一行。Git 还能通过相似度处理改写，此处只接受精确相等。[Git diff](https://git-scm.com/docs/git-diff) |
| GNU diffutils 3.10 | `diff --brief --recursive --no-dereference` 对两个在线目录区分路径、内容及链接变更。样例列出新增与消失的底片袋，支持直观核对路径；清单方式允许两次扫描分开执行。本文工具只给文件身份，不输出逐行补丁。[GNU diffutils](https://www.gnu.org/software/diffutils/manual/html_node/Comparing-Directories.html) |
| GNU coreutils 9.7 | 为第一版所有普通文件运行 `sha256sum` 后在第二版执行 `--check`，可查原路径缺失、索引不匹配、稳定文件通过。新路径需另寻，样本里的空目录与链接也不在这份普通文件列表。Leaf Delta 将它们加入树并核对双向变化。[SHA-2 utilities](https://www.gnu.org/software/coreutils/manual/html_node/sha2-utilities.html) |

负责人为批次 20261201-c1d9afb7 的 P08，类别 G。原创 Python 实现、测试和馆藏样本按 [MIT](LICENSE) 授权。实际使用 Python、POSIX 文件 API、三种本地命令、Superpowers 测试驱动与完成前验证工作流。[阶段证据](WORKLOG.md)

[独立审查、版本与复验结果](REVIEW.md)
