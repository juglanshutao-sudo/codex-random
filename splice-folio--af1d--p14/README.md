# Splice Folio · 修订档案

一张渡口夜班公告有两份校样。周末版改了末班时间，日常版补了候船室名称。把新时间借进日常版后，值班编辑可以查到“23:45”最初是在哪次录入的，也可以重新导出仍写着“22:10”的原稿。

## 试用

需要 Python 3.9 或更新版本及标准库 sqlite3，无第三方软件包。在本目录运行以下命令。示例每一步都会启动独立进程，目录需尚无同名档案。

```sh
python3 examples/night_edition.py ./night-demo
python3 splice.py ./night-demo/bulletin.folio show r1
python3 splice.py ./night-demo/bulletin.folio locate main 9
python3 splice.py ./night-demo/bulletin.folio log main
python3 splice.py ./night-demo/bulletin.folio trace r2 9 --all
```

最终公告为“末班船 23:45”。定位结果中，逻辑位置 9 的字符是“2”，来自 r2 新录文本的位置 0。它由 r4 借入，r4 的父版本仍为 r3。可直接打开[最终公告](evidence/v1/published.txt)、[示例档案](evidence/v1/bulletin.folio)与[命令实录](evidence/v1-session.txt)。

## 建立自己的档案

```sh
python3 splice.py note.folio init --file examples/night-platform.txt
python3 splice.py note.folio branch weekend r1
python3 splice.py note.folio splice weekend 9 14 --text '23:45' --expect r1
python3 splice.py note.folio graft main 9 14 weekend 9 14 --expect r1
python3 splice.py note.folio spans main --start 8 --end 15
python3 splice.py note.folio show main > approved.txt
```

| 操作 | 用途 |
| --- | --- |
| `init [--text S / --file PATH]` | 建立新档案及 main，省略内容即空稿。已有路径会报错。 |
| `branch NAME [REF]`、`branches` | 从指定版本或分支头开新分支，默认起点为 main。列出当前分支与长度。 |
| `splice BRANCH A B --text S` | 将 [A,B) 替换为 S。A=B 表示插入，空串表示删除。支持从 `--file PATH` 或 `--file -` 读取 UTF-8。 |
| `graft BRANCH A B REF C D` | 以 REF 的 [C,D) 替换目标区间，保留原录入版本和源位置；同分支重叠借文使用操作前的快照。 |
| `show [REF] [--start A --end B]` | 将整个版本或指定片段以 UTF-8 写到标准输出，保留换行、BOM 和 NUL。默认读 main。 |
| `locate REF POS`、`spans [REF] [--start A --end B]` | 单码点溯源或输出区间内连续来源片段。输出格式分别为一个 JSON 对象与 JSON Lines。 |
| `trace REF POS [--at REF … / --all]` | 先定位一个已录入的码点，再列出其在各分支头、指定版本或全部版本中的所有位置。空数组表示此来源在该稿不存在。 |
| `log [REF]`、`stats` | 所有修订或指定版本的父链；统计保存的源文本、总逻辑文本及片段描述数。 |

每个版本号形如 r1，永久可读。分支名以 ASCII 字母开头，后续可用字母、数字、点、横杠、下划线，最多 64 字符；r 加纯数字留给版本号。每个成功编辑生成版本，包括合法的空操作。写入在 SQLite 事务内完成。两个客户端持有相同旧坐标时，附上 `--expect rN` 可以使迟到的一方得到退出码 2 和实际分支头，再按新稿复核。正常退出为 0。

## 坐标与存储

所有位置从 0 起按 Unicode 码点计。🌉 占 1 位；e 加组合重音占 2 位；CRLF 占 2 位。输入逐码点保存，允许用户切开组合序列。长度 L 处可以插入、读取空区间；已有字符只能在 [0,L) 内定位。溯源的 `source_start` 是在那次录入的新增文本中的偏移。例如 r2 在文档的第 9 位起插入时间，第一位的源位置为 0。相同字符被重新键入时获得新的录入版本。

SQLite 中每次录入有一个只写一次的 UTF-32LE BLOB，便于在块内按码点区间取字；每个码点占 4 字节，另有 SQLite 元数据。一个片段存录入版本、源起点、长度及在本版的起点。按（修订号，逻辑起点）的主键找出包含目标的片段。分支只新增一个指向版本的名字。编辑复制新快照的片段描述，合并同源连续片段；连续小编辑会积累描述，历史保留会使档案增长。整块输入会驻留内存，适合本地稿本和修订机制实验。

## 核验

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

V0 的逐码点来源判定器在 201 个快照、30 个分支中核对 2,538 个字符来源。V1 的独立 CLI 进程实测并发编辑冲突、失败回滚、同版重叠借文、片段重新合并，以及 Unicode 和特殊换行的字节回读。渡口例档的各版本合计 90 个逻辑码点，磁盘上保存 31 个源码点及 12 条片段描述。这些计数不包括数据库页和索引开销。[验收约定](evidence/acceptance.md) · [V0 原始结果](evidence/v0.txt) · [V1 测试结果](evidence/v1-tests.txt)

## 沿来源追踪一次改动

审核员想知道“23:45”中的“2”有没有进入定稿。运行 `python3 splice.py evidence/v1/bulletin.folio trace r2 9 --all`，r1 至 r4 的结果依次是 `[]`、`[9]`、`[]`、`[9]`。r1 和 r3 的旧时间也以“2”开头，但那个“2”属于原始录入。借文可以让同一源码点在一个版本出现多次，输出会列全。默认按分支名逐行显示；`--at main weekend r1` 可指定稿本。该查询用（录入版本，目标版本，源位置）索引缩小候选片段。旧版档案可以直接只读查询，在下次成功写入时自动增加索引。[示例追踪输出](evidence/v3-trace.jsonl)

种子 1414 的碎片化历史含 241 次快照、13 个分支、13,643 条片段记录。对 13 个来源逐版查找，共 3,133 项结果与独立维护的逐字符快照完全一致，找到 1,819 次出现。逐字符基线执行 3,232,476 次比较。记录中内存数据库查询耗时 17.84 ms，Python 平铺基线为 117.78 ms；该计时只覆盖来源查询，未包含建库、索引维护或命令行启动开销。用 `python3 examples/fragment_history.py` 可重新生成并比较。[实验源码](examples/fragment_history.py) · [原始测量](evidence/v3-history.json)

独立审查用结构完整、源块缺字的 SQLite 档案查出 V1 的导出缺陷。读取路径现会验证片段覆盖、源块存在、UTF-32 字节数和编码；导出命令先在内存或临时文件中填好结果，坏块位于末尾时也能以状态码 2 结束并保持标准输出为空。此检查覆盖被请求区间，未读取的版本不会被全档扫描。[评审原件](../_lab/batches/20261201-af1d1e5384/reviews/P14-storage.md) · [损坏回归测试](tests/test_damage.py) · [V2 复测](evidence/v2-tests.txt) · [V3 全量复测](evidence/v3-tests.txt)

## 参考与工作场景

- VS Code 工程团队说明了原稿与新增缓冲区、切割片段的实际机制，也记录了碎片变多后查行缓慢的问题。他们的产品采用带子树统计的红黑树。本项目采用 SQLite 索引查版本内的起点，并长期保存供稿本追溯的来源字段。 [Text Buffer Reimplementation](https://code.visualstudio.com/blogs/2018/03/23/text-buffer-reimplementation)
- Vim 手册给出一个可复现的实际工作流：撤销第一个词的修改，转而删第二个词，会留下两条可回访的历史；启用持久撤销后可以重开历史。由此推断，校对者可能也需并列保留改稿。本项目显式命名分支，并允许只借另一稿的某个区间。渡口公告为自行编写的模拟稿，未访谈值班编辑。 [Vim Undo Branches and Persistence](https://vimhelp.org/undo.txt.html#undo-branches)
- Unicode UAX #29 定义字素簇边界，一个感知字符可以包含多个码点。本项目选用可复核的码点地址，对组合字符和 emoji 序列不做归一化或自动边界调整。 [Unicode Text Segmentation](https://www.unicode.org/reports/tr29/)

代码、测试和原创样例使用 [MIT 许可证](LICENSE)。运行时仅用 Python 标准库与其 SQLite 绑定。

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P14-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
