# Memo Fieldbook · 旧调查表的备注交接簿

把 dBASE III(+) 的一个 DBF 及其 DBT 备注文件交给下一位整理人员。导出包保留输入字节、原行序和删除标志，另附逐行 JSON、逐块备注和可定位到字节的问题清单。一条土壤样点记录即使指向了损坏的备注，其余字段也能进入交接包。

**真实工作流。** ISRIC 土壤资料系统用 ISISSITE.DBF 记录样点，在 GENERAL REMARKS 填剖面补充说明。技术手册第 41 页解释了修改备注会追加块并更新指针，旧内容仍占空间。按文件中出现的文本顺序还原样点，会把历史版本误配到当前记录。此处据此构造交接演练。随附的八个样点为自制测试数据。独立数据测试来自 QGIS 的 Processing 发行包，仅覆盖普通 DBF。[ISRIC 土壤信息系统手册，第 41 页](https://files.isric.org/public/documents/ISRIC_TechPap15.pdf#page=48)

## 运行一次交接

使用 Python 3.11 或更新版本，标准库即可。在本目录执行，输出路径须尚未存在。

```sh
python3 fieldbook.py export examples/survey/SITES.DBF survey-transfer --encoding cp850
python3 fieldbook.py verify survey-transfer
python3 -m json.tool survey-transfer/manifest.json
cat survey-transfer/issues.jsonl
```

这次导出含 6 个在用样点、2 个软删除样点和 5 个不同的正数块号。块 1 被两行共享，只输出一次；块 3 的两行备注中含有 café；块 4 无可靠结尾，保留待研判的范围；块 99 超出 DBT。另有一条指针为字母。第三条有效备注来自块 5；块 6 的历史文本仅保留在原始文件快照中。成品可直接浏览 [manifest](evidence/survey-export/manifest.json)、[行记录](evidence/survey-export/rows.jsonl)、[备注](evidence/survey-export/memos.jsonl) 和 [诊断](evidence/survey-export/issues.jsonl)。

```sh
# 编码未知时仅展示 ASCII 可读部分，其他文本待确认
python3 fieldbook.py export examples/survey/SITES.DBF undecided-transfer
# 调查人员核实过配对时指定伴随文件。上限按每段正文的字节数计
python3 fieldbook.py export examples/survey/SITES.DBF chosen-transfer --dbt examples/survey/SITES.dbt --encoding cp850 --memo-limit 4096
```

自动配对只查同目录、同名且忽略大小写的 DBT。出现多个候选便列出所有名字，等人工核实。缺件也能导出行。若采用显式路径，请依据原介质目录、备份清单等确认两文件属于同一批。它们可以在不同时间分别更新；从已停止写入的副本开始操作。程序以只读方式打开输入，检查每份文件在拷贝过程中的大小和修改元数据。返回码 0 表示包已写成或成员摘要已通过检查，数据问题计入 summary.issues。返回码 2 表示参数、格式、读写或校验故障。进程被强制终止后应检查 manifest 是否存在，并用新目录重新导出。

## 读交接包

| 成员 | 整理时的用法 |
| --- | --- |
| source.dbf、可选的 source.dbt | 输入的完整字节副本，含字段填充、未分配空间和所有未判定片段。保留原名、长度和 SHA-256 于清单中 |
| manifest.json | 字段描述按物理顺序排列。字段名保留十六进制；重复名字以序号区分。记录长度、文件头长度、显式编码、扫描上限、摘要均可检查 |
| rows.jsonl | 每行一个实际完整记录。row 从 1 开始；offset 是删除标志的绝对位置。fields 数组与清单字段一一对应。字段字节位于 source.dbf 的 [row.offset + field.offset, row.offset + field.offset + field.width) |
| memos.jsonl | 每个被行引用的正数块号一项。以 block 和行字段做连接。完整正文附精确区间和正文 SHA-256。reading 仅对可解释的完整正文给出 |
| issues.jsonl | 每项包含 code 以及行号、字段序号、块号或物理位置。检查 incomplete_row_set 或 unclassified_dbf_tail 可找到行数或尾部数据异常 |

例如从原始快照复核块 1 的正文与结束符。命令输出两个十进制偏移以及结束符的十六进制值。

```sh
python3 - <<'PY'
from pathlib import Path
import hashlib, json
p = Path('survey-transfer')
m = json.loads((p/'memos.jsonl').read_text().splitlines()[0])
b = (p/'source.dbt').read_bytes()
assert hashlib.sha256(b[m['start']:m['end']]).hexdigest() == m['sha256']
print(m['start'], m['end'], b[m['end']:m['terminator_end']].hex())
PY
```

输出为 `512 1023 1a1a`。所有文件偏移从 0 起，区间右端不计入。数值字段保存十进制词形，例如 1.100000。日期与逻辑值做严格转换；不能转换的值可沿字段偏移取回。字符字段仅移除末尾的空格填充，完整字节仍在快照。

## 可恢复的边界

1. **起点与归属。** 间接引用必须是 10 字节 M 字段。空格表示空值，零指向保留头块，负号和非数字分别按非法指针处理。包括软删除行在内的所有已读记录先登记指针，再按唯一块号递增扫描。每段只检查至下一已引用块、实际文件尾或单段上限。相邻指针发生矛盾时，前段可能被过早截断，损坏指针也可能落到旧文本中。成功找到结束符只证明字节布局一致，归属仍依赖来源记录。
2. **结尾与编码。** 双 1A 允许横跨块界。范围内更早出现孤立 1A 且后面有双 1A，报 ambiguous_terminator。只出现孤立 1A 的文件也不输出完整备注。缺双结束符则标出 inspected_end；上限触发单报 scan_limit。默认单段上限 1 MiB，可调至 16 MiB。若无显式编码，含非 ASCII 的整项记 encoding_required；指定编码无法严格解码记 decode_error。语言驱动字节供核查。能用某个单字节码页解码，并不足以坐实原作者使用了该码页。
3. **记录布局。** 只接受 03h / 83h、标准 32 字节描述符、尺寸一致的固定宽度记录。识别 C、N、D、L、M；未知类型只保留位置。行内未知删除标记单报，仍保留固定宽度的行。按头中声明的行数读取，在缺字节或行首 EOF 时停止；尾随的整行或片段留在源快照，不做自动认领。不同版本的 DBT、FoxPro FPT、索引、自动修复及无引用文本重建超出解释范围。
4. **资源与校验。** 程序两遍处理逻辑关系，逐行输出，只保存不同块号的计数和一段有界正文。文件使用只读映射，建议 64 位 Python。verify 按 manifest 重算文件成员摘要；外部保管 manifest 或保存源介质摘要可提供独立的校验依据。未知编码、软删除行和未分配块可能涉及私密原文，交接包按源文件相同访问范围管理。

## 设计参照与差距

查看日期为 2026-12-01 UTC。前三项通过网页正文和 PDF 文本阅读，第四项阅读仓库规范文本，第五项读取本机发行文件并执行独立读器。

| 成果 | 借鉴与可核查的差距 |
| --- | --- |
| [dbfread 2.0.7 Introduction](https://dbfread.readthedocs.io/en/latest/introduction.html) | 流式读、软删除行入口、Linux 上大小写配对和缺 memo 的可选策略。这里保留各状态和原始物理顺序；编码需人工确认。dbfread 的 FoxPro、更多类型和迭代器 API 均超出本项目 |
| [Embarcadero，dBASE .DBF File Structure](https://blogs.embarcadero.com/dbase-dbf-file-structure/) | 逐项对照 III PLUS 部分的头、描述符、删除标志与 512 字节 DBT 块。控制支持范围，避免将同一资料中后期 dBASE 的布局混用 |
| [ISRIC 技术手册](https://files.isric.org/public/documents/ISRIC_TechPap15.pdf#page=48) | 根据 GENERAL REMARKS 的编辑工作流保留未引用原块。实读了说明和操作流程，未取得此系统的原始调查 DBT，不能以演练推断该生产数据库的恢复率 |
| [JavaDBF 收藏的 Xbase File Format Description](https://github.com/albfernandez/javadbf/blob/main/doc/specs/xbase.txt) | 对照 III+ DBT 的头块、两字节结束符和连续块布局。损坏文件缺乏可靠长度，本程序只在有边界的范围内恢复 |
| [QGIS Processing 测试指南](https://docs.qgis.org/3.44/en/docs/developers_guide/processingtesting.html) 和 [GDAL Shapefile 驱动](https://gdal.org/en/stable/drivers/vector/shapefile.html) | 独立读取 QGIS 3.40.6 包的 table.dbf，用 GDAL 3.10.3 比较 9 行 × 3 列全表值。该数据没有外置 memo；DBT 的证据来自针对格式编写的受控故障案例 |

## 重现与阶段记录

```sh
python3 examples/make_example.py regenerated-survey
cmp examples/survey/SITES.DBF regenerated-survey/SITES.DBF
cmp examples/survey/SITES.dbt regenerated-survey/SITES.dbt
python3 examples/check_bounds.py
python3 -m unittest -v test_fieldbook
python3 examples/check_qgis.py
```

最后一条需 Debian 的 python3-qgis-common 和 gdal-bin，读取系统已有的测试表。其他命令无需外部数据或网络。

| 阶段 | 实际变化、验证与剩余 |
| --- | --- |
| V0 | 用对照二进制样例先测跨块结束符、未结束备注与后邻居隔离、越界指针。[实测偏移](evidence/v0-bounds.json)。当时只覆盖裸字节边界 |
| V1 | 实现源文件快照、结构校验、物理行导出、共享备注、显式解码、残缺诊断与完整性复核。8 个 CLI 测试覆盖正常和异常流程，[输出](evidence/v1-tests.txt)；独立 QGIS/GDAL 比较的 27 个值全部相同，[记录](evidence/v1-qgis.json)。尚缺第三方生成的带备注表对照，真实存量库的方言差异仍需人工判断 |
