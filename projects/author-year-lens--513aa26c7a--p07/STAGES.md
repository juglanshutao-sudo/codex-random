# 阶段记录

## V0 · 最小碰撞实验

目标为验证同姓同首字母时的全给名展开与无关姓氏的隔离。冻结输入包含同年 Julia Cole、June Cole、Lia Reed 三项。`python -B evidence/v0/probe.py` 输出初始与最终标签。`pandoc --citeproc --csl evidence/v0/probe.csl --bibliography evidence/v0/input.json evidence/v0/cites.md -t plain --wrap=none` 对同一引用集合输出 Julia Cole 2020、June Cole 2020 和 Reed 2020。原始输入、原型、样式、命令结果及版本在 `evidence/v0/`，文件摘要在该目录 SHA256SUMS。此时尚无合作者、机构、修订比较及年份后缀。

## V1 · 完整可审版本

新增两个固定样式、每个冲突块的逐轮身份集合、书目后缀分配、缺字段提示，以及命令行导出、重开和修订比较。独立对照发现，同一原始冲突块内，两个完全同作者的未决作品可能随另一未决子组共同增加姓名显示深度；据实际 Pandoc 渲染修正该逻辑，并加入四个作品的回归用例。

运行 `python -B -m unittest discover -s tests -v`；9 个测试均运行成功，含 7 次独立处理器文档渲染。原书目及修订书目各 9 项，两种样式的 28 作都逐项比对。当前示例中的三个元数据编辑影响六条标签；原始输出、首次 28 作末端跨 z 的结果、测试运行都在 `evidence/v1/`。阶段清单包含源码、样式、测试和示例的 SHA-256。后续独立审查及其修复尚待实际发生。
