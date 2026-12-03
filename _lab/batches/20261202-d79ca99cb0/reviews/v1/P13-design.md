# P13 普通独立评审

目标为优化器规则作者提供临界峰、可重放的汇合或不汇合见证，以及诚实的有界未知结果。评审者 `/root/design`，冻结 SHA `3afd30d65d2230c11a528dd969a2951ac4836271`。Linux / CPython 3.12.14，冻结副本 `/tmp/d79-designer-v1/fork-normal--d79ca99cb0--p13`，逐文件与 Git 树 blob 哈希比对一致。

运行 `python /tmp/d79-designer-review-p13.py`。覆盖 CLI 的 analyze、另起进程 verify、错误退出及输入文件保护。原有 12 个单测另跑均通过。命令与输入可在脚本及 `/tmp/d79-designer-terms/` 查看，输出留于 `/tmp/d79-designer-p13-run.txt`。

- 自拟 packet(mark(v)) 分叉，一支直接到 end(v)，一支经 packet(tag(v))、mid(v) 到 end(v)。depth=2/states=3 证书重放为 locally-confluent；depth=1 或 states=2 均转为 unknown，并只验证起始峰。
- bell 同时约成 bronze 与 gold，无后续规则，depth=0/states=1 仍能给 distinct-normal-forms、结论 nonconfluent。两边闭合自循环得到 unknown；无临界峰和根部相同结果在最小预算得到 locally-confluent。各案均经新进程重放。
- 改写中途结果为 fake，删除整条峰，分别以码 2 拒绝。无约束 RHS 变量、负深度、states=0 和证书覆盖输入都被拒，源文件未改。
- Knuth–Bendix 的不同不可约形见证与此程序实际输出一致。左线性要求不能被错误加到普通局部临界对检查；程序没有将本地汇合结果声明为全局汇合。它与 CSI 的证书体系不互通，验证器共用同一项内核，这些属于已说明的范围。

## 证书键歧义

在可重放的 diamond.json 顶层插入同名字段，先写 `"verdict":"nonconfluent"`，随后保留原有 `"verdict":"locally-confluent"`。运行 `python fork_normal.py verify /tmp/d79-designer-terms/diamond.trs /tmp/d79-designer-terms/duplicate-verdict.json`，返回 0 并打印 verified locally-confluent。Python 的默认解码保存最后一项，同一个附件却含相反的两个结论。RFC 8259 §4 建议成员名唯一，并指出重复名时不同实现行为不可预测。这个问题不影响正常发出的单键证书，影响外部修改后的证书交换、展示与审阅。建议使用 object_pairs_hook 对所有对象拒绝第二个同名键，顶层 verdict 及路径中 rule 同名均应以码 2 被拒，对照正常、未知、反例证书仍可通过。重放源码位置 `fork_normal.py:81`。[RFC 8259 §4](https://www.rfc-editor.org/rfc/rfc8259#section-4)
