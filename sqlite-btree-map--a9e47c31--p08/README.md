# SQLite B-tree Map · 数据库空间账单

哪个对象占用最多页？索引变大的原因是长键溢出，还是页内有较多空闲字节？把一份已关闭的 SQLite 数据库交给这个只读 CLI，可以从逐树排行追到某个 cell 的物理偏移、溢出页和最后一个空闲字节。输出只包含对象名、页号、rowid 和空间计数。维护者可以用 JSON 归档一次盘点的结果。

## 五分钟试用

需要 Python 3.8+ 和带 SQLite 3.33+ 的标准库。加 `--verify` 需要 SQLite 编译时启用 `ENABLE_DBSTAT_VTAB`。在项目目录内运行，示例路径须是尚未创建的文件。

```sh
python3 examples/make_fixture.py demo.db
python3 btree_map.py demo.db --verify
python3 btree_map.py demo.db --tree by_label --page 3
python3 btree_map.py demo.db --tree by_label --page 377
python3 btree_map.py demo.db --tree by_label --pages --json > by-label.json
python3 -c 'import json; r=json.load(open("by-label.json")); print(len(r["pages"]), r["trees"][0]["bytes"])'
```

本次实测的示例中，`by_label` 占用 173 页，共 88,576 字节。它的三个内部页和二十个叶页带有 150 个溢出页。查看根页 3 的第 0 个 cell，它在页内偏移 463 处，277 字节的键载荷中有 39 字节留在该页。其余 238 字节位于页 377，另有 4 字节链指针和 270 个空闲字节，三项相加正好是 512。SQLite 版本变化可能影响分配顺序，可先在根页的 `cell_detail` 中定位实际的 `overflow` 页号。[完整示例排行](evidence/demo.txt) · [页 377 的 JSON](evidence/overflow-377.json)

## 在自己的数据库上使用

输入应为静态、普通、未加密的 SQLite 3 主文件。使用结束写入后的数据库，或对在线库使用 SQLite 的 `.backup` 命令创建一个新快照。程序拒绝带非空 WAL 或 rollback journal 的输入，并核对文件在扫描前后的身份、长度、修改时间。数据库名可含空格和 URI 特殊字符。输入和被审对象以只读方式打开。输出写到标准输出，诊断写到标准错误。CLI 退出码为 0（成功）、1（输入、对象或核账错误）、2（参数错误）。[SQLite 在线备份](https://sqlite.org/backup.html)

| 想了解什么 | 命令选项和读法 |
|---|---|
| 哪张表或索引占文件空间最多 | 默认按物理字节数排序。PAGES 是该对象的树页加溢出页，SPILL 只计溢出页。 |
| 数据到底占多少字节 | PAYLOAD 包含 SQLite record header 和字段内容，FILL 是 PAYLOAD 除以该树占据的全部物理字节。 |
| 当前有多少空间可供重用 | UNUSED 是已分配给此树的页内空间。全库 freelist 指可整页重用的空间。两者对下次插入的作用不同；VACUUM 后的文件大小取决于重新排布。 |
| 某页对应哪个键或行 | `--page N` 展开 cell 指针目录，给出偏移、物理长度、行号（行表）、左右子页与溢出链起点。溢出页返回来源页与槽号。 |
| 归档一棵树 | `--tree NAME --pages --json` 导出按物理页号排序的账单。筛选应用于展示，完整性检查和文件总计覆盖全库。 |
| 核对原始数据 | `--verify` 对比 dbstat 的树名、路径、页号、类型、cell 数、局部载荷、空闲量、最大单 cell 载荷和物理页长。 |

## 核算方法与边界

从 SQLite 的只读 `main.sqlite_schema` 取得根页，然后直接读取物理文件。表内部、表叶、索引内部、索引叶使用各自的子指针和 varint 布局。`WITHOUT ROWID` 表按索引树遍历。程序依据可用页长计算局部载荷，随后沿 4 字节链接追到链尾。在页内排序 cell 与 freeblock 区间以核对占用、间隔和 fragments，并对重复页、越界及链长不符给出诊断。[SQLite 文件格式 §1.5–1.8](https://sqlite.org/fileformat2.html#b_tree_pages)

每个树页或溢出页满足 `payload + structure + unused + reserved = page_size`。结构字节包括页头、指针、varint、cell 填充及溢出链接。独立 freelist 遍历负责主干页与叶页。auto-vacuum 页图使用 5 字节反向记录，再与树、溢出链和空闲链的正向归属核对。每个物理页须有唯一归属。默认按页流式读取文件并保留页归属表，内存随页数增长。逐页导出或 dbstat 核验还会保存所需页记录。锁字节页的分类依据格式计算，未用大于 1 GiB 的数据库实测。工具不解码记录字段、不重放 WAL，也不检查 SQL 约束或键排序。

SQLite 3.53.1 的 dbstat 对 64 KiB 空叶页可给出 `unused=-8`。本工具依文件格式将偏移零解析为 65536，输出正确值 65528，并在 `dbstat.oracle_exceptions` 明列原值、折算值和页号。该页单独列出，不计入 `matched_pages`。其他数值差异仍使核验失败。[64 KiB 空页实测](evidence/empty-64k.json) · [文件格式中的零偏移](https://sqlite.org/fileformat2.html#b_tree_pages)

## 实测、需求与参照

一位使用 SQLite 收集设备日志的维护者报告，约 32 MB 的预期数据增长成数 GB 的数据库，讨论中用 sqlite3_analyzer 定位空间去向。本项目以“对象排行 → 查看结构开销 → 复核具体页”为操作路径。这个案例证明空间定位是实际排障步骤，未进行用户量或产品效果推断。[维护者的原始问题](https://www.reddit.com/r/sqlite/comments/1mda6ie/)

| 参照和实际查看范围 | 采用的能力、差距和检验方式 |
|---|---|
| SQLite DBSTAT，阅读文档与解码源码，并实际查询本机扩展 | 沿用路径和指标语义。由物理字节独立生成结果后逐页比对，另记录参照实现的异常值与完整文件页归属。[DBSTAT](https://sqlite.org/dbstat.html) |
| sqlite3_analyzer，阅读真实 Firefox 数据库的空间报告和指标定义 | 按占用排序、保留可重开的数据。本项目输出 JSON 和 cell 偏移；参照工具另外提供数据库级汇总 SQL 等报告。[示例报告](https://sqlite.org/sqlanalyze.html) |
| SQLite3 Page Explorer，阅读维护者说明中的分层浏览、freelist 与 cell 行为 | 在终端用根页、子页及溢出链接实现定点查阅。Page Explorer 还提供交互浏览和记录内容显示。[项目说明](https://github.com/siara-cc/sqlite3_page_explorer) |

系统 PROJ 9.6.0 数据库（EPSG v12.004）含有 62 棵树。对 9,359,360 字节的只读副本运行完整 CLI，重开 JSON 核对了 2,285 页，其中载荷共 8,059,219 字节，页内空闲 707,232 字节。最大对象为 `usage`，占 306 页。验证脚本还核对原文件与副本的 SHA-256。仓库只保留验证结果和可重建的自制测试数据。[PROJ 原始输出](evidence/proj-verification.json)

```sh
python3 -B -m unittest discover -s tests -v
python3 -B examples/probe.py
python3 -B examples/verify_real.py /usr/share/proj/proj.db
```

项目号 `20261201-a9e47c31-P08`，负责人 `/root/p08`。用 Python、SQLite 和系统 PROJ 数据完成实现与验证。解析器依据公开格式独立编写。PROJ 数据由各原始机构维护，未再分发。[PROJ 数据来源](https://proj.org/en/stable/resource_files.html#proj-db) · [阶段和证据](docs/iterations.md) · [独立评审](docs/review-p07.md)
