# PO Release Delta · 翻译发布差异审查

上一版和候选版都显示“6 条消息中已翻译 5 条”。菜单中的“关闭”却在新版本被标为 fuzzy，默认编译时会消失。同时，另一条翻译恢复，刚好抵消了计数变化。PO Release Delta 按语境和原文对齐两个 gettext PO 文件，给发布负责人列出具体受影响的消息、复数形式和参数。

## 运行示例

需要 Python 3.10 或更高版本，使用标准库。下载此项目目录后在目录中运行。两个 PO 应属于同一语言和软件消息域。

```sh
python3 po_delta.py examples/baseline.po examples/candidate.po --template examples/release.pot --all
python3 po_delta.py examples/baseline.po examples/candidate.po --template examples/release.pot --json > release.json
```

示例退出 1。输出中 `Close` 的 `menu` 语境出现 fuzzy，`distance` 语境仍可用。任务队列译文的复数形式 1 把第 2 个参数从整数改为字符串。打印票据从 fuzzy 恢复，剩余数量的类型错误由上一版本继承。查看[文本结果](evidence/demo.txt)和[完整 JSON](evidence/demo.json)。

```sh
python3 po_delta.py examples/candidate.po examples/candidate.po --all
python3 -B -m unittest discover -s tests -v
```

自比较展示遗留缺陷并退出 0。使用 `--json` 可获取所有事件及两侧行号、源文件引用、具体类型和门禁状态；普通文本省略继承项，`--all` 展开。输入文件只读，重定向结果请使用新路径。

## 发布判断

| 项目 | 如何解释 |
|---|---|
| translated | 已填写全部所需形式且没有 fuzzy 或越界形式的消息数。输入语法及 C 参数合同另行检查。 |
| introduced / fixed / inherited | 以「语境、msgid、问题类型、形式、参数与差异描述」逐项比较。一个旧债条目也能引入新的独立问题。 |
| added / removed | 两版的活动键变化。没有当前 POT 时，删除可能意味着源程序已退役该文案，默认供人工复核。要求逐项审批可加 `--fail-on-removal`。 |
| --template FILE.pot | 判断缺失键是否仍被当前源代码请求，同时检查复数原文及 C 格式标记漂移。两版共同缺少但模板要求的键列为 inherited，其首次引入时间需要旧 POT 才能追溯。 |
| --fail-on-review | 对新出现的格式扩展、复数译文省略整数参数或格式标记移除等人工判断项也返回 1。 |
| 退出码 | 0 表示此次比较无阻断项，1 表示有新问题或已启用的门禁生效，2 表示文件、语法或参数不可用。 |

比较过程中将空字符串语境与无语境分开，忽略历史注释和 obsolete 项。UTF-8 PO 支持跨行文本、转义字节、活动标记与源文件引用。冲突的目标语言、重复键、非法复数字段及完全空输入都会触发输入错误。若旧目录缺少 Language 头部，会提示人工核实。实质更改 msgid 或语境后，作为键的增删报告，维护者可以结合源代码判断是否为同一条文案的迁移。

## 参数和复数规则

- `c-format` 检查支持常用 POSIX 整数、字符、指针、字符串、浮点数、长度修饰、编号重排、动态宽度与精度，以及 `%%`。相同参数编号可重复。混用编号和顺序、编号缺口或复用时类型冲突会阻断。其他方言的标记在 JSON 的 other_format_flags 汇总，交由对应编译器校验。
- 明确声明格式的当前 POT 优先，其次采用各自 PO 的显式标记；当候选版丢失标记时，仍参考上一版显式声明。显式 no-c-format 可关闭 PO 推断。本工具比较转换类别及修饰符，强调保留整数表示法；它不进行 C ABI 推导。
- 通过目标文件的 nplurals 枚举所需槽位（1–32 个），缺失、空串和越界分别进入逐槽审查。识别 Plural-Forms 声明变化并提示维护者检查，不执行其中的表达式。源单数和复数的参数允许不相同；仅在与两种源文的参数都不相容时报告。省略整数有时来自语言的单数规则，默认保留人工判断。语义、语法质量、复数表达式正确性及每个区域实际采用的单数槽位需要其他工具或译者确认。
- 单一消息域、UTF-8、常规 GNU PO/POT 为本版输入边界。显式编码不符触发输入错误。扩展格式指令标注为 format-review。继续用 `msgfmt --check` 编译发布文件；本报告用于解释两次发布之间的变化。

## 需求和参照

- GNOME 翻译项目记录了字符串冻结期间添加语境会使已有翻译变成 fuzzy，并提出审核要求。由此选择按消息语境比较发布版本。[GNOME 字符串冻结指南](https://wiki.gnome.org/TranslationProject/HandlingStringFreezes)
- Django 的发布流程会跳过 fuzzy 译文，并展示了参数不匹配引起的编译错误；不同语境可使用相同英文原文。此工具沿用相同键和覆盖概念，另行声明支持的格式方言。[Django 翻译文档](https://docs.djangoproject.com/en/5.2/topics/i18n/translation/)
- GNU msgfmt 的检查和编译用于单次构建；这里在 CI 中按基线提取新旧问题，保留历史债务供译者安排。[GNU msgfmt 手册](https://manpages.debian.org/trixie/gettext/msgfmt.1.en.html)
- Weblate 的质量检查覆盖未填完的复数译文，并区分单一计数可省略占位符的情况。这里把缺失形式绑定到目标槽位，单独显示可能需要译者确认的整数省略。[Weblate 质量检查](https://docs.weblate.org/en/latest/user/checks.html)
- Linux man-pages 的 printf 文档说明参数重排、星号宽度及精度对参数位置的影响。将这些规则落实为带类型的参数表，而非统计百分号数量。[printf(3)](https://man7.org/linux/man-pages/man3/printf.3.html)

## 验证与数据来源

随附的两份法语工单菜单 PO 和 POT 为原创小样。另在实际 TeX Live 安装器的法语翻译上运行了对照和单一变异试验。401 个活动键中原有 400 个已译，遗留问题 1 个。在临时副本给 None 加 fuzzy 后，候选版已译降至 399，新缺陷 1 个。可用相同版本的外部原件运行以下复现；输入哈希、实际计数与控制结果保存在[实测结果](evidence/texlive-fr.json)。仓库没有复制 TeX Live 的原文或译文数据。[TeX Live 源目录](https://tug.org/svn/texlive/trunk/Master/tlpkg/translations/)

```sh
python3 -B evidence/real_catalog.py /usr/share/texlive/tlpkg/translations/fr.po
```

[开发与验证记录](evidence/stages.md) · [自动化测试记录](evidence/tests.txt)
