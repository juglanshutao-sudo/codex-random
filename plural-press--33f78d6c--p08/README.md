# Plural Press · gettext 格式参数校对

翻译者可以把 `"%s 有 %d 条提交"` 写成 `"%2$d 条提交属于 %1$s"`。如果误写成 `%1$d`，程序会把字符串指针当作整数。Plural Press 在交付 PO 前定位这类参数错误，给出译文的实际行号、原文位置、上下文和源代码引用，方便在编辑器中直接修正。

## 五分钟试用

进入本目录，需要 Python 3.10+，无运行时第三方依赖。实测 Debian 13、Python 3.12.14。

```sh
python3 plural_press.py examples/git-de.po
python3 plural_press.py examples/review.po
python3 plural_press.py --include-fuzzy --json examples/review.po > review.json
```

第一个文件摘自 Git v2.49.0 的德语翻译。4 个带标志的条目共 6 段译文均通过。第二个是专为练习编写的反例，将报告两处问题。

```text
examples/review.po:13: type msgstr ['receipt']: argument 1: expected string (%s), found signed int (%1$d)
  msgid at PO line 10
  #: ui/receipt.c:91
examples/review.po:19: missing msgstr[1]: argument 1: expected signed int (%d), found no argument
  msgid_plural at PO line 17
```

把练习文件复制到自己的目录，把第 13 行改成 `"für %1$s"`、第 19 行改成 `msgstr[1] "%d Pakete"`，再对副本运行命令。默认检查即会通过。`--include-fuzzy` 还会指出待确认的 `Tray %d` 译文混用了 `%s`。

支持多个文件及标准输入 `-`。输入只读。退出码 `0` 表示已检查段落符合规则，`1` 表示存在格式、参数或复数槽数量问题，`2` 表示读取、参数或 PO 结构错误。多文件会处理完所有输入并返回最高退出码。JSON 的 `schema` 为 1，逐文件列出 `stats`、`diagnostics`。格式参数差异带 `argument`、`expected`、`actual`、`source_field`、`source_line`。诊断的 `line` 是 PO 物理行，`references` 保留上游 `#:` 行，二者可跳转到不同文件。[实际 JSON](evidence/review.json)

## 检查规则

- 只选显式 `c-format`，`no-c-format` 优先。忽略其他语言、`possible-c-format`、历史 `#|` 原文和废弃 `#~` 条目。默认跳过 fuzzy 及空译文，单独计数。未标记的 `80% full` 不会触发警报。在标记条目中，`%%` 是字面百分号。
- 读取 UTF-8（可有 BOM）、LF/CRLF、`msgctxt`、续行、单数、按索引连续排列的复数槽及常见 C 转义。拒绝不支持的转义（包括八进制/十六进制字节）、字段顺序及未知语法。此工具检查参数，完整目录的重复消息、语言头一致性等仍由 gettext 构建流程验证。
- 转换支持 `diouxX`、`aAeEfFgG`、`cs`、`p`、`n` 以及适用的 `hh h l ll j z t L`。识别 `- + # 0`、空格、`'`、`I`、常量宽度、精度和 `*`。按声明的转换类别匹配，区分带符号/无符号、窄/宽字符串及整数长度。`d`/`i` 等价，浮点数显示格式可以改变。检查参数签名，无格式输出执行，也没有对每一种标志与转换的显示效果进行验证。
- 每个 `*` 各占一个有符号整型参数。支持 POSIX `$` 重排、同类型复用；显式位置须从 1 连续到最大位置（最多 4096）。混用位置模式、同一位置异型、超大位置号以及未知转换会有诊断。GNU PO 中的 C99 整数宏支持 `<PRI{d,i,o,u,x,X}{8,16,32,64,LEASTn,FASTn,MAX,PTR}>`。`MAX` 与 `j` 长度等价，其他族按可移植的类型区分。例如将 `%<PRIu64>` 改为 `%<PRIx64>` 合法，改为 `%<PRIx32>` 会报告位宽不符。GNU `%m`、C23 宽度修饰符及未知宏产生诊断。
- 复数按 `msgid_plural` 检查各非空 `msgstr[i]`。两种常见的双形规则 `n != 1` / `n == 1`（含反向写法）可证明某一槽仅表示一个，默认允许这一槽省略任意参数，包括数量、姓名和路径。保留已使用参数的类型和多余参数检查。其他规则保守地要求参数齐全，有头部时校验槽数，缺少头部时按现有槽检查。不同语言的 `0` 槽可能并非单数。GNU 还用分布与 `range:` 作更细判断，见能力对照。

## 审核单数译文保留的信息

队列界面有两处 `One job for %s`，相同原文在操作面板和报表分别翻译。GNU 的格式校验允许单数译文写成 `Ein Auftrag`，即使它省略了负责人的姓名。团队如要求译文保留英文单数原文使用的参数，可以开启内容校对。

```sh
python3 plural_press.py examples/singular-content.po
python3 plural_press.py --keep-singular-arguments examples/singular-content.po
```

第一条通过。第二条只指出 `operator-panel` 上下文的第 11 行，报告 `singular-missing` 和单数原文第 9 行。把这一行改成 `msgstr[0] "Ein Auftrag für %s"` 后，内容校对也通过。两个上下文的复数原文都含数量 `%2$d`，单数原文没有这个参数，因此它仍可省略。

该选项仅在上述可证明的单例槽生效，沿用正常检查的空译文和 fuzzy 策略。若单数源与复数源的同一位置使用不兼容类型，它会定位 `source-contract`，提醒维护者先核对原文。工具用原文参数位置表达信息保留要求，具体文字意义仍需译者判断。[完整样例](examples/singular-content.po) · [GNU 与内容校对结果](evidence/experiment-v3.json)

## 需求、参照与验证

服务对象是已经使用 gettext 的本地化维护者。现有工作流用 `xgettext` 标记格式字符串，翻译者改写并以 `msgfmt` 校验。在 Git 德语目录中实际看到 2,281 个 `c-format` 条目及按参数位置重排的复数译文。一次把真实条目的 `%s` 改成 `%d` 的受控修改使两种 CLI 都返回 1。由此推断，提供精确的续行位置和可解析诊断可以帮助 CI 生成定位链接。未做用户计时、访谈或采用率调查。[参照与样本来源](evidence/sources.md) · [差分原始结果](evidence/differential-v2.txt)

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tests/compare_msgfmt.py  # 需 PATH 中有 GNU msgfmt
python3 -B tests/catalog_experiment.py  # 84 种 PRI 宏与单数校对复核
```

验收条件是实际 PO 可读、合法重排及字面百分号零误报、突变给出正确槽和物理行、坏输入给出可识别的退出码，并用另一个程序测重叠方言。V3 通过 17 组单测、27 组 GNU CLI 差分。Git v2.49.0 德译整库 2,335 段非空 C 格式译文全部通过，GNU 编译后的 MO 可重开。真实宏突变被双方定位在第 1,377 行。跨 84 种宏的 2,688 条合成压力样本中，两种工具都检出全部 141 个参数变异。[单测](evidence/tests-v3.txt) · [迭代、整库测量与复现](evidence/versions.md)

本项目位于 `plural-press--33f78d6c--p08`，负责人 P08。核心实现在 `signatures.py`、`po_reader.py` 和 `plural_press.py`。开发使用 Python 标准库、GNU gettext 与 Debian 环境。项目原创代码与自制样例使用 MIT 许可，Git 译文摘录单独遵守上游 GPL v2。[许可](LICENSE) · [Git 上游许可](examples/GIT-COPYING)
