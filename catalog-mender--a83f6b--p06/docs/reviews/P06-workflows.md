# P06 Catalog Mender · 独立交付复核

复核人 workflows。冻结版本 `c2227c57`，使用 git archive 干净提取。阅读 README、po_format.py、reconcile.py、catalog_mender.py。Linux、Python 3.12.14、GNU gettext-tools 0.23.1。GNU 工具取自 Debian trixie 的 gettext 包，直接解压到临时目录。责任人 P06 产品维护者。

**原始结论：需修正。** 项目给出的完整 PO 在 GNU msgfmt 编译阶段有两处致命错误。两种故障分别可由独立的极小输入重现。

| 检查 | 观察 |
|---|---|
| 正常及重开 | 新建西班牙语两槽 PO，语境 counter，Spool/Spools 对应 Bobina/Bobinas，POT 添加新文件位置。refresh 返回 0，1 matched；audit JSON 为 1 active、1 ready、0 blocked。GNU msgfmt 编译成功。Python gettext.GNUTranslations 从磁盘重新打开 MO，npgettext('counter','Spool','Spools',2) 得 Bobinas。用输出 PO 作为输入再次刷新，字节完全相同。 |
| 畸形输入 | 在最后一行给 msgstr 一个未闭合的双引号。退出 2，指出第 8 行及 expected one double-quoted PO string；已存在的输出字节完全保留。 |
| 复数源文更名 | 仅将模板复数源文从 Spools 改为 Replacement spools，保留上下文与单数原词。refresh 报 0 matched、1 new、1 newly archived；GNU msgfmt 报第 15 行 duplicate message definition，退出 1。gettext 的语境及单数身份与归档的条目相撞。 |
| 前一源文与标记 | 旧译文含 `#, fuzzy`、`#\| msgid "Ancestor"`，新模板在相同消息上加入 `#: controls.py:91`。refresh 报 1 matched；GNU msgfmt 在第 9 行 syntax error，退出 1。检查生成文本，前一消息被放在 references 和 flags 之前。 |
| 随附交付 | 从随附 POT 和翻译运行 refresh 得 4 matched、2 new、2 newly archived。GNU msgfmt 报第 31 行 syntax error 及第 47 行 duplicate message definition，退出 1。冻结版 examples/refreshed.po 有相同的两处错误。 |

正常入口及 GNU 复现命令如下，当前目录为产品目录。

```sh
python3 -B catalog_mender.py refresh examples/messages.pot examples/pl.po -o /tmp/independent-pl.po
msgfmt -o /tmp/independent-pl.mo /tmp/independent-pl.po
```

独立全套实验运行 `PYTHONDONTWRITEBYTECODE=1 python /tmp/workflows-06/check.py`。本次 msgfmt 为 `/tmp/workflows-06/gnu/usr/bin/msgfmt`，动态库来自同一包的 usr/lib/x86_64-linux-gnu。建议按 GNU 语法将前一源文置于常规注释和 flags 之后；用可重新读取且不会产生重复定义的形式保留冲突历史及原译文。修复后需验证随附示例、两个单因子输入和第二次刷新，编译并读回 MO。审核仅确证结构和交接行为，未评判西班牙语/波兰语翻译质量。

Google 的 mdBook 翻译指南明确要求在模板更新后运行 msgmerge，并由译者复核 fuzzy；这为工具的交接任务提供实际流程依据。[mdBook 翻译流程](https://github.com/google/mdbook-i18n-helpers/blob/main/i18n-helpers/USAGE.md) · [GNU gettext](https://www.gnu.org/software/gettext/)
