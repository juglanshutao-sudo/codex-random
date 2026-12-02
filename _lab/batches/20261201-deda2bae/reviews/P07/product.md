# P07 样式溯源工具独立评审

评审 task ID 为 /root/review_interaction，未参与实现。V1 提交 55c8e4adfbfb8352b5f230dff97cefd574aca023，目录 tree bd7034c78194352168854018df812d8cda40bd36。核对 README、样例、源码、三项设计参照及说明书 §8–10。Linux，Python 3.12.14，Pandoc 3.1.11.1。

在评审目录执行 `python cli_probe.py "$SRC"`，SRC 使用 versions.tsv 对应的冻结目录。见同目录 cli-output.txt。另于源目录执行 `python -B -m unittest discover -s tests -v`（9 项通过）与 `python -B tools/check_pandoc.py`。后一项用 Pandoc 真正生成的正文确认 First_20_paragraph 链依次经默认、Standard、Text_20_body，不完整项为空。

- **普通交稿**。list 枚举四段，diff 的 JSON 保存为磁盘报告并重新解析，左缩进是 source，文字颜色是 value。另插新段后按 --after-number 3 对齐第 2 段，双侧 id 都是 field-note，变化为空，Pandoc 也能读到插入的新段及原文。
- **错误输入**。环形父链返回 1 和 “inheritance cycle: P1 → Field → Field”，段号 99 与坏 ZIP 返回 2 并指出原因。
- **跨成员同名反例**。保留正文第 2 段位置，将其引用替换成 HeaderOnly；仅在 styles.xml 新建同名自动段落样式并声明 9cm 左缩进。内容成员没有对应的自动或命名样式。实测 inspect 返回 0，issues 为空，最终值打印 9cm 和 automatic/HeaderOnly@styles.xml。ODF 的自动样式以所定义的 XML 成员为作用域，正文的悬空引用没有被识别，尚会向校对员报告错误来源。定位 style_descent.py 的 Document.inspect() 首次选取样式时，auto_content、named 之后继续回退 auto_styles。由 P07 负责人去除跨成员自动样式匹配；应复验同名冲突、合法命名回退、已知默认声明保留以及悬空退出 1。V1 待修。

LibreOffice Style Inspector 的主要价值由属性历史和覆盖关系体现；范围限定于整段显式标量，没有字符选区或布局计算。ODF 成员作用域是本轮核心差距。Pandoc 模板工作流已实际交叉验证。通常的比较、导出和重开得到支持，不能对上述悬空正文作完整来源保证。
