# P13 系统语义独立终审

评审人 `/root/systemscheck`。初审 `a14f9e4e`，复验冻结提交 `366c02388968d747db0f9d2b188e2ebea8c6f545`，从 `git archive` 独立解包运行。结论为通过，初审的默认文本读数问题已闭环，未发现交付阻碍。

## 见证与名称

运行 `python3 -B defence.py samples/punctuation.json --query 'a, b'`，preferred 和 stable 都将两份外延写为 `{a, b} / {"a, b"}`，可从文本区分单成员和双成员。再把第三个论点依次改成含双引号及箭头的名称、空集符号。打印的集合、查询、攻击与反击边均保留引用边界；名称“∅”显示在引号内，空外延仍单独显示 ∅。

## 分量计数、见证和改边复用

通过标准输入向 `tasks.py` 提供 170 个互不相连的三点完全互攻组和两个孤立点，共 512 个点。执行 `python3 -B tasks.py - DS-ST --query 0a --add isolated isolated --json`，再用 `DC-PR` 重复。改前两项均有 3 的 170 次方个外延（82 位整数），选中指定论点的计数为 3 的 169 次方，反见证数为其两倍。实际单见证有 172 个成员，每组一个，另含两个孤点。给其中一个孤点加自环后，两项任务都只重算 1 个分量、复用 171 个；stable 外延为零，DS 实质回答为 null，纯全称为真。preferred 的计数保持，正见证移除了自攻论点。

## 外部系统与执行范围

`python3 -B verify.py` 的七组检验、`python3 -B verify_tasks.py` 的四组检验全部通过。运行 `PYTHONPATH=/tmp/p13-clingo-28a1 python3 -B compare_aspartix.py /tmp/p13-aspartix-28a1`，用 clingo 5.8.0 对照原始编码的 24 张结果表全部相符。我另按 ASPARTIX 系统页 Input Format 的第二幅公开六点图录入九条攻击边，独立用 clingo 获取三族解并对照普通 CLI。grounded 仅有空外延，preferred、stable 均为 {a,e} 与 {b,e}，逐成员一致。结论适用于完整枚举最多 16 点、单项模式最多 512 点且每个弱连通分量不超过 16 点的已声明范围。[ASPARTIX 系统页](https://dbai.tuwien.ac.at/proj/argumentation/systempage/dung.html)
