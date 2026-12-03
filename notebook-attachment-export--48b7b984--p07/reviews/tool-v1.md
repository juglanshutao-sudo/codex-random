# 独立工具审查 · P07

评审 /root/p16，从提交 feb01e3b3000a8c6dd267793975de6571d86e86c 的冻结副本运行。将 nbconvert 上游 attachment.ipynb 导出并用 Pandoc 重开，再逐个读取本地图片，与独立 nbconvert HTML 导出的 data URI 字节比较。两张同名图摘要各异、顺序和字节均正确，第二次导出所有文件相同，原件 SHA-256 保持。另造两个单元，测试数组/字符串 source、引用式图、围栏伪引用、异名同图去重及缺图与 HTML 告警，主程序表现符合文档。[复验代码](tools-probe.py) · [原始输出](tools-results.txt)

**V2 应修复验证器误报。** 在第一个真实包中仅交换两个单元 Markdown 的图片目标，保留图片文件和清单。两张图均能打开，学生将看到顺序颠倒的内容。检查器仍退出 0 并报告两张图均已验证。它目前只比较全书路径计数。应使检查能发现跨单元调换，最少按单元顺序比对路径及出现次数；增加同一单元中两图互换的回归对照。只核对文件摘要不足以证明与对应的原始单元一致。

**V3 可提升 HTML 图片的实际移交。** 合成讲义的独立 HTML img 虽带有效附件仍保留失效 URI，目前告警是准确的；可实现文档限定的支持范围，如只重写 img 的 attachment: 源，保留 alt/尺寸并继续排除代码字面量、按摘要去重。使用 HTML 重开同时检验所有支持的图片。nbformat 允许 Markdown 和 raw 单元携带独立附件字典。[格式说明](https://nbformat.readthedocs.io/en/latest/format_description.html)

从项目目录可运行 `/tmp/48b7-oracles/bin/python -B reviews/tools-probe.py . /tmp/48b7-sources/attachment.ipynb`。V1 主路径通过；等待修复后独立复验。
