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

- 输入为 ZIP 形式的 ODT。按段落族收集正文、标题、列表、章节中的显式 `style:paragraph-properties` 和 `style:text-properties` 的属性。内容引用优先在本文件的自动样式中寻找，父级引用查找命名段落样式，再回落到同族默认。数字和单位保留 XML 原样。
- 输出反映属性声明，未计算百分比、字体替代、简写与长写的展开或应用默认值。未展开复杂子元素（例如制表位）、字符区间、条件样式重算、表格、页眉页脚、文本框、批注或修订列表。每个 XML 成员的读取上限为 32 MiB。
- 指定 `--after-number` 可以校对移位段落。相同文本并不保证段落身份唯一，可查看 JSON 中的 xml:id。终端预览最多 110 个字符。

## 复验与来源

```sh
python -B -m unittest discover -s tests -v
python -B tools/make_examples.py
python -B tools/probe.py
python -B tools/check_pandoc.py
```

后两条需要 Pandoc，实测 3.1.11.1；CLI 与回归使用 Python 3.12.14。样例生成固定 ZIP 元数据。探查独立读取 ZIP 声明并用 Pandoc 重开两份样例；外部工作流脚本另用 Pandoc 自带的参考模板生成一份新稿，再检查生成器实际使用的样式链。

[立项、三项参照及工作流依据](docs/design.md) · [迭代记录](docs/iterations.md) · [V0 原始探查](evidence/v0.txt) · [段落列表](evidence/list.txt) · [来源检视](evidence/inspect.txt) · [双稿 JSON](evidence/compare.json) · [回归记录](evidence/v1-tests.txt) · [第三方生成稿实际检查](evidence/pandoc-workflow.txt)

本目录程序、构造的 XML 与巡测故事均为原创，按 [MIT 许可](LICENSE) 发布。运行时只用 Python 标准库。参考文档以链接记录，Pandoc 与其自带模板仅用于当地验证，不随包分发。
