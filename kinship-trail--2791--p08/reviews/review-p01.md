# P08 家谱证据链 · V1 独立评审

评审者为 /root/p01，未参与 P08 登记和开发。冻结提交 3bf05482481a427ebe27a14d80d88a9f9aa8a041，树 edacfeb312f2177fede61c496e223670f4cc6217。将快照复制至 /tmp/p01-independent/kin。Linux 6.18.64 x86_64，Python 3.12.14。

## 外部样本及端到端

运行 `sh verify.sh`，11 项测试通过，4 个上游输入哈希及 5 个再生成报告全部一致。独立执行 `python -B kinship.py audit examples/upstream/maximal70-tree1.ged --json` 得 4 人、2 家庭、3 边、无诊断。`python -B kinship.py path examples/upstream/remarriage2.ged I1 I2 --limit 1 --json` 得总数 2、长度 1、truncated=true，首条家庭 @F1@，4 行证据 7、13、21、22；逐行与源文件原文比对均一致。查阅 read_records、Tree.qualification、按家庭分类构边、DFS 祖先环检测和保存所有前驱的 BFS。[上游复婚样本](https://github.com/FamilySearch/GEDCOM.io/blob/d56ab29d7fc5d7ebdf6c236b80581224283808a9/testfiles/gedcom70/remarriage2.ged)

## 定向复现

在冻结项目根运行如下代码创建 3 份单一改动的输入，然后分别执行 `python -B kinship.py path FILE C U --json`。

```python
from pathlib import Path
b = Path('examples/mixed.ged').read_text()
Path('unicode.ged').write_text(b.replace('1 NAME Lan /Wu/', '1 NAME Lan /Wu/\n1 NOTE alpha\u2028beta'))
Path('bad-cite.ged').write_text(b.replace('2 SOUR @S@', '2 SOUR @T@'))
Path('no-id.ged').write_text(b.replace('0 TRLR','0 INDI\n1 NAME No /Links/\n0 TRLR'))
```

1. **合法文本里的 U+2028 使整个家谱不能查询。** unicode.ged 得退出 2，`line 7: malformed GEDCOM`。Python splitlines() 把 NOTE 内 U+2028 当物理分行。GEDCOM §1.3 规定 CR、LF 或 CRLF；U+2028 不在 §1.1 禁用字符内。请按格式切分，确保插入一条物理 NOTE 后，其后原文的行号只增加 1。原案例对沿用原文行号的审计有直接影响。[FamilySearch GEDCOM 7 规范](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html)
2. **错类的引文指针被静默列为收养史料。** bad-cite.ged 保留原收养关系但将 L12 的来源改指 INDI @T@。实际 diagnostics=[] 且边的 citations 包含 {source:@T@, line:12, title:"", page:42}。SOUR 记录缺失时同一路径亦会产生空标题。应保留原句，分别标记无目标、目标不是 SOUR，避免作为已解析的引文呈现。亲缘边有其自身的互指依据，不应随引文错误无故消失。
3. **无入向指针的无 ID 个体阻断无关查询。** no-id.ged 实得退出 2，`line 43: INDI requires an identifier`。规范 §1.3 允许无其他结构指向的记录不带 xref。这个匿名人物追加在末尾，与 C→U 无关。支持隔离此类记录，或以诚实的代表方式给出计数/告知，避免一个匿名记录阻断全树。直接对其他匿名记录生造持久 GEDCOM ID 会误导核证。[FamilySearch GEDCOM 7 规范](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html)

## 判定与深化

复婚路径的条数、来源以及截断结果可靠。上述三个具体输入暂不通过。V3 优先完善收养事件与来源的可追溯性，可以将 SOUR 记录的 TITL、PAGE 的原文行号一并输出，明确 FAMILY/INDI 身份互证与原始史料引文各支持什么；实测多个家庭、不同家长、不同引文及不存在来源时的表现。此次没有以项目的子集解析器替代通用 GEDCOM 合规测试。
