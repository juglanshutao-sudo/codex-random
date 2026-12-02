# P07、P14、P16 数据结构与取证独立评审

评审任务为 `/root/review_structure`。本人担任三项普通项目的导入、实现语义、参照及交付评审，未参与三项项目的设计或实现。2026-12-02 UTC，从实验库提交 `1d4e50401e9cd5884536567b52d4120084c133ed` 用 `git archive` 仅导出三个目录至 `/tmp/ece7-review-structures`。以下是对该提交 V1 的初审。环境为 Linux x86_64，常规入口使用 CPython 3.12.14，原生 Cairo/XSD 对照使用系统 Python 3.13.5、PyCairo、lxml。运行均以 Python 的 -B 或 PYTHONDONTWRITEBYTECODE=1 禁止写字节码。评审实验仅在临时目录，未更动作者内容。

## P07 语层对照

**结论。** 正常导出、层筛选、断链留痕和公共档复现通过。发现一个阻碍全范围通过的导入缺陷，能把合法 EAF 的完整时间错误归为不可解。

- 阅读 `tier_relay.py` 的建索引、前项分组、祖先追索、排序和原子导出，以及 README、阶段记录、用例及 `evidence/check_public.py`。官方 EAF 3.0 XSD 的 `TIME_SLOT_ID`、`ANNOTATION_ID` 为 xsd:ID，时间槽、父注释和前项引用为 xsd:IDREF。层名和父层名为 xsd:string。pympi 源码中的 `get_parent_aligned_annotation` 也沿父引用找时段。作者对 ELAN 原生导出、论坛需求和 act 的比较有行为与范围说明；本轮独立执行对照限于 XSD 和公共 EAF。
- 实跑 `python -B -m unittest -v`，12 项通过。以原档执行 `tier_relay.py examples/harbor.eaf --sort time -o /tmp/ece7-review-structures/harbor.tsv`、`tier_relay.py examples/harbor.eaf --tier 词义 --format json`。两份导出与随附件逐字节相同，依次为 5、2 行。测试另从 TSV 重读带引号、换行和制表符的值，并检验输入坏掉时保留旧报告。
- 以公开 pympi 3.0 档重跑 `python -B evidence/check_public.py /tmp/p07-real.eaf`。档案 SHA-256 为 `05a396cd3c80f14ed091159bb24c49c3ad7f4860eb5581b10b1d29566466375e`。8,778 行中直接 2,823、继承 3,990、未解决 1,965。a6784→a2395→a1 的开始/结束槽为 ts2/ts19，时段 2000–5000 毫秒。
- **中等，正确性，需修。** 在 harbor.eaf 只把 `TIME_SLOT_REF1="ts1"` 替换为 `TIME_SLOT_REF1=" ts1 "`。用 `lxml.etree.XMLSchema(etree.parse("/tmp/ece7-public/P07-3")).validate(etree.parse(path))` 返回 True，`python -B tier_relay.py <修改档> --strict --format json` 却退出 1，5 行全报 begin_slot_missing。另从原档把两处 `ANNOTATION_REF="u1"` 改为 `" u1 "`，XSD 同样通过，四个子项错误失链。两例的 IDREF 值在 XML Schema 空白折叠后均指向原对象。现实现直接以字符串查字典。建议 V2 按 ID / IDREF 类型处理声明、引用及重复检测，保留原 xsd:string 层名，复验前项排名、两个导出格式与严格模式。
- **深化依据。** 在 8,778 行公共输出另算，1,965 条异常都来自 words-timesub 层；开始和结束各有 1,572 次缺时，合并后涉及 1,572 个不重复时槽。分层与按唯一时槽聚合可帮助整理者确定需回查的对象数，给 V3 以现成的真实量测标准。

## P14 直带几何

**结论。** 核心实现和交付主流程通过。已有重扫性能限制有可复验的具体影响；原始 bands 入口的文案需澄清。

- 阅读 `span_foundry.py` 中矩形事件、截面运算、量测、规范带读取和存档；核对 Cairo Regions 的 subtract/xor、Qt QRegion 的 paintEvent/setRects 及 Skia Spanerator/Iterator。三份本地快照的 SHA-256 与作者记录相符。Cairo 另实际执行原生 API。
- `python -B -m unittest discover -s tests -v`，7 项通过。以 CLI 将 repaint 表达式写盘、由该结果再次读入，stdout 与随附 `repaint.result.json` 逐字节一致（7 带、70/58）；toggle 输入导出与其随附件一致（13 带、788/128）。
- **独立原生对照。** 在独立脚本 `/tmp/ece7-review-structures/compare_cairo.py` 中固定 seed=1407，生成 125 对坐标落在 x=[−27,28]、y=[−18,19] 的不等大、可重叠矩形集合（每侧 0–13 个矩形）。每对分别执行 Cairo 1.18.4 的 union、intersect、subtract、xor。枚举 Cairo 的矩形回算格点，用四邻外露边求周长。500 个结果对项目的覆盖、面积、周长和再次重载全部相符。本次原生对照只涉及这些整数范围。
- **低，格式说明。** 把 `{"bands":[[0,1,[[0,1],[1,2]]]]}` 从 stdin 交给 CLI，会报 spans must be positive, ordered and separated；`{"bands":[[0,1,[[0,2]]],[1,2,[[0,2]]]]}` 报 vertically mergeable band。源码与测试明确要求调用者预合并，README 表格中“同带相接区间合并，邻接同形带合并”容易被读作入口代为合并。建议 V2 在表格中说明拒绝的例子；rects 输入可以用作自动规范化的入口。
- **中等，性能深化。** 对 n=300、600、1200，令矩形为 `[i,i,2*n-i,2*n-i]`，i 从 0 到 n−1。每组重跑三遍，毫秒分别约 [10.30,10.29,10.25]、[48.53,45.04,46.45]、[179.49,180.13,178.89]。三组结果均只有一带，对应面积 360000、1440000、5760000。每个事件高度重复排序/扫描活动端点，在这个输入上产生近二次增长。V3 可用该族衡量优化；保留随机、稀疏岛和相交/高输出输入，分别检查几何真值和时间代价。

## P16 谱牒年界

**结论。** 在原创样例与记录完整的普通行上，家族推理、见证日差和导出通过。GEDCOM 7 合法文本的行处理与多行页码存在一项阻断问题。外包区间有独立复现的漏检。

- 阅读 `gedread.py` 的行、日期、引文读取，`relations.py` 的反向引用和循环隔离，`bounds.py` 的双向传播，`chronicle.py` 的冲突和行号输出。对照 FamilySearch GEDCOM 7.0.18 §1.1、§1.3、§2.4、CONT、PAGE 与 FAMC；标准对 BEF/AFT 的界确实包含端点，Gramps 的 UnbornParent/YoungParent 检查另带年龄设定。作者还列出 FamilySearch 的数据问题校对工作流，未宣称私家谱误报率。
- `python -B -m unittest -v` 12 项通过。CLI 从 `examples/river-register.ged` 输出 JSON 和 `--person '@I2@'`，分别与交付内 demo.json、person.txt 逐字节一致。确认两条见证 276 天/1 天，前者跨两条家庭边，另一条仅属个人。原测试中同日边界、养育/受疑/否证、坏层级、来源及日期行均有实际运行。
- **中等，导入及证据完整性，需修。** 从原档仅替换 L10 PAGE 的字符串。换为“码头簿〔TAB〕第三叶”，stdin 入口返回 2，并把合法的 U+0009 报成 L10 非法控制字符。换为“码头簿〔U+2028〕第三叶”同样返回 2，把同一物理行人为分作两行，指到 L11。GEDCOM §1.1/1.3 明确允许 TAB，§1.3 物理行终止仅 CRLF、CR、LF。再将这一个 PAGE 值改作 `3 PAGE 码头簿`、下一行 `4 CONT 第三叶`，标准 CONT 为文本换行；程序成功返回 0，但 JSON 只留下 `pages:["码头簿"]`，核查人员丢失关键页码“第三叶”。建议 V2 修复物理行切分和允许字符判定，解码 PAGE 文本续行，保留可追索的物理行位置，增加以上三例及 CRLF/BOM 回归。
- **中等，已明示的推理局限。** 父 @P@ 出生 1850，子 @C@ 有 1800、2000 两份出生记录并记载死亡 1950。用双方 FAMS/FAMC.PEDI BIRTH 及 FAM.HUSB/CHIL 连结。两份出生说法分别违反父子先后及生卒顺序，程序只报 alternative-claims，两条日期取外包区间后给孩子推得 1850-01-01…1950-12-31，冲突列表为空。可验 V3 是否能在保留未知/近似候选从宽处理的同时，展示每项候选被排除的行和约束。应把这类情况呈为另类见证，沿用当前已明示的家庭推导前提。

以上为同一评审人在固定提交上所得的三项初审；修订版需要另绑定提交重验。

## P07 修订版复验

受审提交 `e5b4ad4502c6796e2ee3e3269d3ae83db1a0abf4`。同一独立评审读取 `/tmp/ece7-audit/p07-v3/REVISION`、快照及变更，使用上述环境与同一公共语料。初审中的 IDREF 缺陷已关闭，V2 修订与 V3 分层质量报告通过。

- 用独立脚本在第一个样本上逐个改变时槽引用、上级引用、时槽声明、注释声明、前项引用；最后一项在属性两端分别使用 XML 制表及回车字符引用。五个输入均经官方 XSD 验证；正常 CLI 使用严格模式均返回 0，逐行除来源文件名外的全部导出字段与原作一致。将层名和上层名保持两端有空格时，仅准确输入完整层名能选中；规范化后重复的注释 ID 返回 2。
- 实跑原 12 项测试全过。在异常夹具和公共档上各从 CLI 另取逐行 JSON，与 quality 的各层原行数、受影响行数、各问题次数和第一条见证逐字段比对。两份结果分别为 4/4 行（2 层），8,778/1,965 行（6 层），两次严格模式均返回 1，两个交付的质量 JSON 与计算结果相等。质量报告按问题计数并提供首条见证。唯一时槽总数仍需从逐行结果计算。
