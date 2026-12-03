# 版权段落地图 · DEP-5 Atlas

Debian 打包者可以用这个离线命令行工具，查出一个源码路径最终使用了哪段版权声明，以及一次调整会影响哪些文件。典型场景是更新上游版本时挪动了一段例外规则，复核人需要在合并之前找出受影响的文件。结果给出命中链、版权字段、许可证简称、段号和源码行号。所有操作只读。

## 先看一份补丁

演示工程有 6 个真实文件条目。打开 [补丁影响报告](demo/reroll.txt) 即可看到两处变化。打包者补录了网格素材，同时把字体代码例外移到了通用规则前面。两条规则仍然都命中字体代码，最终登记的持有人却从 Harbour Lab 变成 North Quay，许可证简称没有变化。[原声明](demo/before.dep5) · [候选声明](demo/after.dep5) · [完整覆盖地图](demo/audit.txt) · [可重开的 JSON](demo/reroll.json)

在本项目目录运行，要求 Python 3.9+ 和标准库，离线运行无需安装包。

~~~sh
python3 dep5atlas.py audit demo/source demo/before.dep5
python3 dep5atlas.py explain demo/before.dep5 'docs/star*.md' src/detail/glyph.c
python3 dep5atlas.py diff demo/source demo/before.dep5 demo/after.dep5
python3 dep5atlas.py diff demo/source demo/before.dep5 demo/after.dep5 --json > reroll.json
python3 -m json.tool reroll.json
~~~

## 对自己的源码运行

从解开的 Debian **源码包根目录**收集相对路径。把两版声明放在树外比较，避免把工作用副本计入交付文件。命令的第一个目录参数决定实际核查范围。安装目录中可拿到已发布的声明，但二进制安装路径通常已改名或移位。例如 adduser 源码中的相对路径是 `adduser`，安装到 `/usr/sbin/adduser`。

~~~sh
python3 dep5atlas.py audit ./unpacked ./unpacked/debian/copyright
python3 dep5atlas.py diff ./unpacked ./unpacked/debian/copyright ./copyright.proposed
python3 dep5atlas.py explain /usr/share/doc/adduser/copyright adduser AdduserLogging.pm
~~~

`explain` 可以对尚未导入的路径做假设性查询，用源码相对路径且省略开头的 `./`。`audit` 和 `diff` 扫描普通文件、隐藏文件及符号链接条目，跳过名为 `.git` 的版本库元数据。链接只按自身名称匹配。扫描遇到不可读或特殊条目会退出并报告路径。完整报告写至标准输出，语法、路径或读取错误写至标准错误并以 2 退出。成功生成报告以 0 退出，包括发现漏配的情况。例子 `python3 dep5atlas.py explain demo/before.dep5 /absolute` 会以 2 退出。

## 如何读结果

- `F2@L9` 表示第 2 个 Files 段，从声明文件第 9 行起。多模式在同一段内是并集。同一路径以最后一个命中段为准。`overridden` 和 `wins` 逐条给出实际命中的模式。独立 License 段和头部中的包级 License 不参与排序。
- `MATCH` 数当前树中命中该段的路径，`WIN` 数以该段为最终声明的路径。`unmatched` 是零命中，`shadowed` 是命中后全部被后段覆盖，`active` 至少一次生效。`UNCOVERED` 是路径没有命中任何段。在空树或节选树中，这些数只描述当前输入。
- `*` 和 `?` 均可匹配斜杠、点号。方括号是普通字符。反斜杠只能转义星号、问号或反斜杠本身。模式按空格、制表符和换行切分，文件名中的空格可用问号匹配。排除某类文件要靠后段覆盖，感叹号本身是普通字符。
- `diff` 固定同一棵树，比较每条路径的最终版权文本、License 简称及赢家段的整组模式，区分 `copyright`、`license`、`rule`、`coverage-gained` 和 `coverage-lost`。只移动行号、同段模式顺序变化不会制造变更。JSON 保留两边命中链与实际字段。比较范围限于分派字段，独立许可证正文、双重授权的法律效力和文件内部版权另行核查。
- 输入接受 DEP-5 1.0 的 HTTP/HTTPS 标头、换行字段、大小写无关字段名和扩展字段。注释行以列首井号表示。头部的 Files-Excluded 属于打包工具扩展，分析的是传入的实际树。许可证文本完整度由打包者或其他审查工具核查。运算量约与路径数乘模式数成正比。

## 真实需求、选择与参照

2026-12-02 查阅。观察与功能取舍如下。

| 参照 | 查到的需求与现有能力 | 本项目的取舍与差距 |
| --- | --- | --- |
| [Debian copyright-format 1.0 §§5.2, 6.9](https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/) | 规范示例有一般版权、打包文件及特定补丁例外，明确规定最后匹配段生效。 | 用实际路径展开规范，保留全部命中段。字段校验仅覆盖分派所需部分。 |
| [python-debian 的 Copyright API](https://python-debian-team.pages.debian.net/python-debian/html/api/debian.copyright.html) | 库可解析、重写版权文件，按路径找到最终 Files 段。 | 采用相同末段语义，打印被覆盖的段，并比较两个声明。工具只读，无格式保持写回接口。 |
| [Lintian 末位全局通配警告](https://udd.debian.org/lintian-tag/global-files-wildcard-not-first-paragraph-in-dep5-copyright) 与 [遗漏路径警告](https://udd.debian.org/lintian-tag/file-without-copyright-information) | 两类维护问题分别是后段意外覆盖、源码文件没有声明。 | 从实际文件展示覆盖与漏配，便于定位补丁影响，检查范围窄于 Lintian。 |

真实使用迹象来自 [adduser 3.152 的源码树](https://sources.debian.org/src/adduser/3.152/)。2026-12-02 实测整包 134 条路径、47 个 Files 段。`adduser` 命中 F1、F3，而 `AdduserLogging.pm` 命中 F1、F6。二者最终都用 GPL-2+，说明仅展示许可证名会隐藏持有人差异。维护者会从逐路径影响报告受益是设计推断，尚无用户访谈。

## 检查与许可证

~~~sh
python3 -B -m unittest discover -s tests -v
curl -fsSL https://deb.debian.org/debian/pool/main/a/adduser/adduser_3.152.tar.xz | python3 -B evidence/check_adduser.py
~~~

第一条离线检查特殊模式、覆盖、影子/空段、符号链接、输入错误，并通过真实 CLI 重建并重开演示。第二条是可选的真实包复核，读取源码归档目录，没有解包或执行其中的程序。脚本核对 [Debian 发布描述文件](https://deb.debian.org/debian/pool/main/a/adduser/adduser_3.152.dsc) 所列归档字节数与 SHA256。结果见 [实测证书](evidence/adduser-3.152.json)。项目自身与原创演示文件使用 [ISC 许可证](LICENSE)。演示声明中的组织名与授权字段是测试数据。仓库不重新分发 adduser 源文件。版本检验经过见 [阶段记录](STAGES.md)。

## 单个模式的删除影响

运行 `python3 dep5atlas.py impact demo/source demo/before.dep5 --rule 1 --pattern 1`，可以在不改动声明的情况下检查删掉某一处模式的影响。两个数字从 1 起数。报告按实际源码路径区分后段仍胜出、同段另一个模式也命中、回退到前段、失去覆盖，并列出变动前后的段号；加 `--json` 可查看双方完整版权及许可证字段。示例的 src/* 命中两条路径，其中一条仍由 F2 决定，另一条会失去声明。[示例报告](demo/pattern-impact.json)
