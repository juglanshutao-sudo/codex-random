# P06 首轮操作审查

评审 /root，没有参与该项目的实现。Git 源树 e2c0537c80456de232956d6c2c479b898e88e5a6。使用系统 MakeIndex 2.17 和独立制作的 13 行索引。先由 makeindex printer.idx 与 makeindex -r -o noauto.ind printer.idx 得到印版，再用 python -B galley.py [ -r ] printer.idx 对照，检查源行。罗马页 iii–v、引号保护的文本 !、6–8 的隐式合并、9–14 的开闭锚点、带 textbf 的 17–19 都与印版一致。-r 仅拆隐式范围；上述显式范围保持。

**LG-01，原生可接受的排印命令导致整份报告失败。** 在 backslash.idx 写三行，内容分别为反斜线开头的 indexentry，实际输入示例如下。

```tex
\indexentry{Note@\normalfont Note}{2}
\indexentry{Note@\normalfont Note}{3}
\indexentry{Note@\normalfont Note}{4}
```

系统 makeindex 接受三行，生成 normalfont Note 的 2--4 范围。galley.py 返回 2 并报“同名显示条目无法唯一连接原生输出”。检查 native_groups 中的文本替换将排印命令中起始的反斜线和 n 一起去除。需保留字面命令、处理真实物理换行，并核对长行折行和不同条目拥有相同显示文本的情况。

**LG-02，书籍校样定位。** 当前 13 行试样的首个条目是 Signal，原生排印顺序为 Amplifier、Relay、Signal、Tape；报告按录入顺序给出 Signal、Relay、Amplifier、Tape。对照纸面页要求在两个顺序间查找。建议深化时提供基于实际 MakeIndex 顺序的校样阅读，保留输入行索引与 JSON 的可追溯性。

结论：需修复 LG-01 并重新与外部 MakeIndex 比对。
