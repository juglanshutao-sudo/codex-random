# Margin Merge · 三方稿本合并

两个人从同一份稿本出发，一个改标题，另一个加附注，两个人又改了同一句。Margin Merge 自动合入独立修改，用稳定的冲突编号让校对者在三个原文版本之间取舍。JSON 报告保留每段在祖本、左稿、右稿中的起讫行号、精确文字和三份输入的 SHA-256。适合校对 UTF-8 文字稿、配置和行式记录。

## 使用

Python 3.9 或更新版，无第三方运行依赖。在当前目录执行。三个位置参数的顺序为**祖本、左稿、右稿**。输出写往标准输出，重定向请选择独立于三份输入的新文件。

```sh
python3 merge.py examples/base.txt examples/left.txt examples/right.txt
python3 merge.py examples/base.txt examples/left.txt examples/right.txt --json > report.json
python3 merge.py examples/base.txt examples/left.txt examples/right.txt --choose C1=right > resolved.txt
python3 -B -m unittest -v
```

前两条因尚有分歧退出 1；第三条完成裁定后退出 0。错误参数、非 UTF-8 或 NUL 输入返回 2。选择可重复指定，保留尚未裁决的冲突。--choose 支持 base、left、right。编号来自当前三份稿本，输入修订后需重新审阅。单次只产生一种输出；可手工编辑输出解决无法整段采纳的冲突。

示例得到包含新标题和附注的四至五行稿件，唯一的分歧是清点七盏还是八盏灯。可直接打开[带标记预览](evidence/marked.txt)、[完整报告](evidence/report.json)、[采用右方计数的成稿](evidence/resolved.txt)。

## 合并规则

两个逐行 SequenceMatcher 对齐都使用同一祖本，关闭 autojunk 以保留重复行的匹配机会。将替换、删除和插入锚定到祖本的左闭右开区间，排序后一次扫描合成连通簇。不同侧的改动跨多段间接重叠时整簇判定。位于替换起点之前或终点之后的插入单独合入；落于替换内部的插入进入该簇。两方在同一空隙插入相同文字合为一份，插入不同文字产生冲突。两个相邻行被分别替换允许直接合并。该约定可能比 Git 的冲突分段更细。

对每簇分别重放两侧编辑；两侧相同则采纳，单侧等于祖本时采纳另一侧，否则保留三份内容。所有报告区间从零开始，不含终点。报告中同一侧每个区间无缝覆盖原输入。分隔约定为 LF；原有 CRLF、UTF-8 BOM 与末尾无换行都按原文保留。冲突预览为标记另起新行，所有边界原文以 JSON 为准。标记长度大于输入行首可能混淆的连续符号数。

逐行对齐不能推断段落移位或文字表达的实际意图。重复行可能有多种等价锚点，此实现选择 SequenceMatcher 的确定性结果。算法处理内存内文本，最坏对齐时间二次，JSON 会完整记录各侧内容。适用于可在内存内审阅的文本稿本。项目不改动源稿或启动外部编辑器。

## 开发与证据

负责人 /root/p12，20261201-62de97 的 P12。类别 G。V0 用含独立标题、相异计数及独立附注的三稿检验最高风险，确认同一份输出包含三侧冲突原文与两项独立更改。V1 增加逐侧坐标、可裁决证据报告、错误码和碰撞避让。3,375 组三稿穷举校验坐标与重构不变量；测试还覆盖整段删除内插、相邻改动、同位插入、CRLF、无末尾换行、错误拒绝。四组用 git merge-file -p --diff3 独立对照，干净结果字节相同，重叠替换双方均报冲突。[实跑记录](evidence/tests-v1.txt)

三方合并是 Git 文档明确的协作工作流，结构化行号与可重构证据能否提升人的审稿效率是产品假设，未做用户研究。项目由本批原创实现，使用 Python 标准库；Git 仅供可选测试。

- [Git merge-file](https://git-scm.com/docs/git-merge-file) 给出了共同祖本与两个版本的合并、状态和 diff3 预览。实际执行此工具作为比较基线。
- [merge3](https://github.com/breezy-team/merge3) 提供标注行及具名区域的合并 API。调研查看 README 与用例，本作着重保存三份来源区间和逐冲突显式裁决。
- [node-diff3](https://github.com/bhousel/node-diff3) 区别补丁、差分与三方区域。调研查看项目文档，本作选择行级 UTF-8 CLI，未覆盖该库的通用数组接口。

## 延时审稿与手工裁决

先导出裁决计划，保留三份输入的内容摘要及所有冲突编号。将 decisions 内的 null 改为 "left"、"right"、"base"，或形如 {"text":"count the lanterns again at midnight\n"} 的对象。空字符串表示删除，未填的 null 保留为未解决。JSON 支持多行、CRLF 和末尾不带换行的精确文字。

```sh
python3 merge.py examples/{base,left,right}.txt --plan-template -o draft.json
python3 merge.py examples/{base,left,right}.txt --plan examples/plan.json -o approved.txt
```

这里使用 Bash 的花括号展开，也可像开头示例那样逐个列出路径。生成空计划会返回 0；应用计划时仍按未解决冲突数是否为零返回 1 或 0。[已填写样例](examples/plan.json) · [采用新稿的输出](evidence/manual.txt)

应用前复核格式版本、每份输入的 SHA-256 和完整冲突编号集。输入发生任何字节变化都会要求重新审阅。摘要绑定输入身份；审稿人的身份与签名未在此格式中验证。选用 -o 将在同目录暂存并原子替换目标，校验失败时保留旧目标。shell 的 > 在启动程序前即打开文件，需保护已有成稿时请使用 -o。

V2 针对独立评审提出的旧编号误用，加入可重开计划与 -o 保存。当新增前置冲突使 C1 改指另一处时，旧计划返回 2，现有成稿字节保持不变。V3 支持独立于三侧的作者手工裁决，可保留精确字节：无末尾换行的中文、带 CRLF 的段落、删除、类似冲突标记的文字均有实测。报告在 choices 内记入实际裁决供复查。输入仍限 UTF-8 文本；该程序无法验证合并后的内容是否符合业务语义。[十项测试记录](evidence/tests-final.txt)

## 最终验收

V3 代码版本 `6621013a1108` 已完成独立复验。3,375 组三稿的重构校验；手工修改保留原始换行，输入变更时拒绝旧裁决计划。 [初审、修正与复验记录](reviews/README.md) · [项目元数据](project.json)
