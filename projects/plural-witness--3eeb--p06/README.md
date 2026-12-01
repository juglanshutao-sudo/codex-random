# 复数见证 · Plural Witness

维护 gettext 翻译时，知道“第 2 个译文空了”仍然很难重现用户看到的文本。复数见证读取 PO 文件的 `Plural-Forms`，给每个索引找一个实际整数，并把缺失、空白、多出的译文定位到行。运行只需 Python 3.10 或更新版本的标准库。已验证 Linux x86-64 / CPython 3.12.14。

## 检查发布目录

在本目录运行下列命令。翻译文件保持只读；所有结果写到标准输出。

```sh
python3 plural_witness.py examples/django-pl.po --at 22 --at 111
python3 plural_witness.py examples/incomplete.po
python3 plural_witness.py --json examples/django-pl.po > report.json
```

第一个样本是 Django 5.2 管理后台完整的波兰语翻译。五条复数消息都填了四个译文。数量 1、2、0 分别选择索引 0、1、2，22 选择索引 1，111 选择索引 2。工具还在第 32 行指出，整数输入永远无法选择索引 3。程序保留译者填好的第四项，并把这项信息标成警告。[真实样本](examples/django-pl.po) · [完整报告](evidence/django.json)

第二个样本包含一个千分位以上才能触发的分支。报告指出第 10 行的 `msgstr[1]` 在数量 1000000 时为空，第 8 行的词条缺 `msgstr[2]`（数量 0），第 11 行则多了 `msgstr[3]`。把第 10 行的译文填好、把第 11 行的下标改成 2，再运行同样的命令即可得到退出码 0。这个示例演示自订规则，语言惯例和译文质量仍须由译者判断。[待修示例](examples/incomplete.po) · [诊断结果](evidence/incomplete.json)

| 用法 | 行为 |
| --- | --- |
| `--at N` | 单独列出指定数量选择的索引或计算错误。可重复传入。 |
| `--scan LAST` | 连续检查 0 到 LAST（含），默认 200，上限 100000；边界探针另计。 |
| `--include-fuzzy` | 默认跳过标为 fuzzy 的复数词条，并报告跳过条数。启用后也检查草稿。废弃条目始终跳过。 |
| `--json` | 输出可重开的 UTF-8 JSON，包含规则、覆盖方式、触发数量、行号、索引、消息与上下文。 |
| `--strict` | 通常错误退出 1、仅警告退出 0。启用后警告也退出 1。不可读文件、无效 UTF-8 或错误参数退出 2。 |

## 数量结论如何得出

表达式经词法分析后生成语法树，解释器按 GNU 的 64 位 unsigned long 整数模型逐节点运算，包括乘除余、加减、比较、逻辑非、短路与/或及右结合的条件表达式。输入从 0 到 18446744073709551615，整数加减乘按 64 位回绕，除零只在实际执行的分支触发错误。表达式解析和 PO 字符串反转义均直接处理文本。

- **exact-periodic** 给出尾部周期起点 `cutover` 和 `period`。常数恒定，`n % m` 在正除数下以 m 为周期，`n` 与常数 c 的比较在 c+1 后恒定。组合节点取子项起点最大值和周期最小公倍数。因此检查前缀和一个完整周期就覆盖全部 uint64 输入，包含分支中的算术错误。Django 样本从 2 起每 100 个数量重复，检查 0–101 即可证明第四个索引不可达。
- **sampled** 用于无法构造上述证明，或前缀加周期超过 4096 个代表值的情况。除连续前缀，也检查常数和整数端点的邻域，以及模余数与阈值对齐后的边界。此时 `unobserved` 表示当前输入未找到见证；`witness` 是已检查数量中的最小命中值。其他数量仍可能触发该分支或新的错误。
- 所有声明的索引均参加译文完整性检查，包括没有整数见证的索引。完全缺失的表头、重复词条/索引、越界值、空字符串和纯空白译文分别定位。缺少单个译文时报告其 `msgid_plural` 行，因为缺失字段自身没有行号。语法结构错误以首个不能继续解析的位置为准。

## 数据与适用范围

支持 UTF-8 PO（含 BOM）、多行拼接、常用 C 风格字节转义、空行、注释、`msgctxt` 和复数索引。支持每个目录 1–64 个词形、文件最大 16 MiB、表达式最多 256 个标记和 2048 个字符。仅含单数的目录可以省略复数头。需要审核其他编码时应先把 PO 另存为 UTF-8。规则与特定语言是否契合、十进制小数类别、布尔表达式以外的自订编程语法、占位符和格式串完整性属于其他检查范围。形式证明和运行模型均以 64 位无符号整数为边界。

Django 样本按项目 BSD 三条款许可证分发并保留原文件署名。其余实现、测试和缺陷示例为本项目编写，未另行指定开放源码授权。资料和比较方法列在立项记录。[Django 5.2 原件](https://github.com/django/django/blob/5.2/django/contrib/admin/locale/pl/LC_MESSAGES/django.po) · [样本许可证](examples/Django-LICENSE) · [GNU gettext、Weblate、Babel 与 Poedit 对照](evidence/design.md)

## 复核

```sh
python3 -B evidence/probe.py
python3 -B -m unittest -v
python3 -B evidence/check_c.py
```

最后一项在具有 64 位 unsigned long 的平台上使用 C11 编译器 `cc`，编译源码内固定的七条参考公式。它不读取 PO 文件，仅作开发验证。1017 个固定数量共作 7119 次 C 对照，实际结果为零差异。[对照结果](evidence/c-oracle.json) · [测试日志](evidence/final-tests.log) · [迭代与审查](evidence/iterations.md)

项目为批次 20261202-3eeb2655 的 P06，由 /root/p06 开发。使用 GitHub 连接器取得固定版本样本和源码，搜索服务查阅原始资料，CPython、标准库 unittest、C11 及 Superpowers 的完成前验证方法用于复核。
