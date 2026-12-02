# P06 Catalog Mender · 最终独立复验

**通过。** 复核人 workflows。从 `67088ef58f44bc36be005751cc8e7305bbcc3f8a` 单独归档项目。Linux、Python 3.12.14、GNU gettext-tools 0.23.1。原有 GNU 编译的两种致命错误均已修正。

- 分别从头刷新前一源文带 fuzzy 和新源位置的样本、语境相同而复数源文改变的样本，以及随附波兰语数据。这三份输出均经真实 msgfmt 编译，返回 0。独立西班牙语两槽正常样本再次刷新字节一致，GNUTranslations 从生成的 MO 读回 Bobinas。畸形引号返回 2，既有输出保持原有字节。
- 新建法语样本，在 rack 和 tape 两种语境使用同一单复数源词 Roll/Rolls。将两项撤出模板后，history --context rack --msgid Roll 仅取回 Bobine/Bobines。普通刷新保持空白；指定 --suggest-archived 时恰有一项 fuzzy 候选，随后 audit 将其列出。编译后的运行时返回 Rolls。译者清除 fuzzy 后，重新编译，运行时复数为 Bobines。
- 再次撤出已确认的记录并随后恢复。此时 rack 有两份相同译文的归档，程序报告 0 offered、1 ambiguous，运行时返回 Rolls。history 仍可看到两份，另一个语境未混入。整个版本链上的各份 PO 都可编译。
- 指向实际 GNU 工具运行 `python -B -m unittest discover -s tests -q`，14 项通过，未跳过。原反例和新增工作流分别由 `python -B /tmp/workflows-06/check.py <冻结项目目录>`、`python -B /tmp/workflows-final-06/v3.py` 执行。GNU 命令为 `msgfmt -o build.mo refreshed.po`，运行时用 gettext.GNUTranslations.npgettext 复核。

此次验证覆盖单域 UTF-8 和两个具体语言的结构与恢复行为。翻译质量、其他编辑器是否保留归档及各项目自身的格式串约束仍由对应发布流程检查。
