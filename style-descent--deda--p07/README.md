# 样式继承检视器

一段文字明明仍然缩进 0.8 cm，为什么修改模板后它的反应变了？这个离线工具从 ODT 里逐层读出默认、命名和自动段落样式，显示每个声明来自哪个包成员。两版之间，数值变化和来源迁移会分开标记。

## 试一次交稿复核

在本目录使用 Python 3.10 或更高版本，无需安装库。打开 [修改前](examples/field-before.odt) 和 [修改后](examples/field-after.odt) 可读到同一份巡测手记。

```sh
python style_descent.py list examples/field-before.odt
python style_descent.py inspect examples/field-before.odt 2
python style_descent.py diff examples/field-before.odt examples/field-after.odt 2
python style_descent.py diff examples/field-before.odt examples/field-after.odt 2 --json > review.json
python -m json.tool --no-ensure-ascii review.json
```

在第二段，旧稿的 `fo:margin-left` 声明依次为默认 0cm、Body 0.3cm、Field 0.8cm、P1 0.8cm。新稿去掉 P1 的缩进，最后一次声明回到 Field，报告为 `source`。同段文字颜色从 #343434 变为 #24485b，报告为 `value`。读纸面时，两稿的缩进看起来相同，清理手动缩进之前可借此判断它是否仍覆盖模板。

段号从 1 开始。新稿有插段时，先分别运行 list，按预览文字核对位置，再用 `diff before.odt after.odt 2 --after-number 3` 比对不同段号。每条命令均接受 `--json`。报告包含两侧段落、声明链与包成员，最后一项是优先级最高的已找到声明。diff 另有 `added`、`removed`、`overridden`（只有被遮盖的历史变动）。链条变化也会保留。

退出码 0 表示成功读取，1 表示选中段落的继承链不完整，2 表示输入错误。遇到循环或悬空引用时，报告保留已找到的声明并在 issues 中给出原因。缺失的文件、重复定义、坏 ZIP/XML、错误媒体类型或越界段号在 stderr 提示。

## 解释范围

- 输入为 ZIP 形式的 ODT。按段落族收集正文、标题、列表、章节中的显式 `style:paragraph-properties` 和 `style:text-properties` 的标量属性，以及整个制表位集合。内容引用优先在本文件的自动样式中寻找，父级引用查找命名段落样式，再回落到同族默认。数字和单位保留 XML 原样。
- 输出反映属性声明，未计算百分比、字体替代、简写与长写的展开或应用默认值。其他复杂子元素（如首字下沉、背景图）、字符区间、条件样式重算、表格、页眉页脚、文本框、批注或修订列表未纳入。每个 XML 成员的读取上限为 32 MiB。
- 指定 `--after-number` 可以校对移位段落。相同文本并不保证段落身份唯一，可查看 JSON 中的 xml:id。终端预览最多 110 个字符。

## 制表位如何继承、替换与清空

打开 [制表位校样](examples/tab-stops.odt)。第 2 段把父样式的 2cm、4cm 两个制表位整体替换为 3cm；第 3 段显式清空集合，仍可沿默认的 1cm 间距跳转；第 4 段从未声明集合。JSON 中，空数组表示显式清空，没有属性键表示未找到声明。每个制表位保留属性名与 XML 原值，包括定位、对齐方式和前导符。

```sh
python style_descent.py inspect examples/tab-stops.odt 3
python style_descent.py diff examples/tab-stops.odt examples/tab-stops.odt 2 --after-number 3
python style_descent.py inspect examples/dangling-scope.odt 1
```

最后一条用保留的异常样例演示作用域，退出 1。仅在 styles.xml 声明的自动样式 HeaderOnly 无法提供正文所引用的段落样式，报告仍列出已知默认属性。

实际用 LibreOfficeDev 26.8 重开校样、输出 PDF 并重新保存 ODT，六行中有五行的制表符位置与声明预期一致。第一行的命名子样式在原稿上应沿 Survey 继承 2cm、4cm，重存后的文档没有这个集合，PDF 首个制表符实测 1cm。此差异保留在可运行校样中。详见[原始坐标、重存前后来源](evidence/v3-writer.txt)与[规范依据](docs/design.md)。

## 复验与来源

```sh
python -B -m unittest discover -s tests -v
python -B tools/make_examples.py
python -B tools/make_tab_examples.py
python -B tools/probe.py
python -B tools/check_pandoc.py
python -B tools/check_writer.py --soffice soffice
```

probe.py 和 check_pandoc.py 需要 Pandoc，实测 3.1.11.1；CLI 与回归使用 Python 3.12.14。Writer 验证另需本机 LibreOffice 与 Poppler 的 pdftotext。样例生成固定 ZIP 元数据。探查独立读取 ZIP 声明并用 Pandoc 重开两份样例；外部工作流脚本另用 Pandoc 自带的参考模板生成一份新稿，再检查生成器实际使用的样式链。

[立项、三项参照及工作流依据](docs/design.md) · [迭代记录](docs/iterations.md) · [V0 原始探查](evidence/v0.txt) · [段落列表](evidence/list.txt) · [来源检视](evidence/inspect.txt) · [双稿 JSON](evidence/compare.json) · [回归记录](evidence/v1-tests.txt) · [第三方生成稿实际检查](evidence/pandoc-workflow.txt) · [V2 评审反例复验](evidence/v2-after.txt) · [V3 运行记录](evidence/v3-tests.txt) · [V3 制表位差分](evidence/v3-tab-diff.txt)

本目录程序、构造的 XML 与巡测故事均为原创，按 [MIT 许可](LICENSE) 发布。运行时只用 Python 标准库。参考文档以链接记录，Pandoc 与其自带模板仅用于本地验证，不随包分发。

## 独立验收

复验源码为 `5b62d4e42b4a`，项目树为 `7c8917a1ce02`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P07/)。
