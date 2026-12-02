# TFM 字偶核对器

给旧 TeX 字体维护者的一把命令行量尺。输入两个字体编码槽，看 TFM 的 lig_kern 程序经过哪些指令、命中了哪条字距或联字规则，再导出整套有效字偶以供对账。原版 Computer Modern Roman 10 pt 的 192 条有效规则中，181 条为字距，11 条为联字。[完整 CSV](evidence/cmr10-pairs.csv) · [实际逐步输出](evidence/AV.txt)

## 使用

在本项目目录运行，依赖 Python 3.8+ 标准库。TeX 仅用于额外的独立排版对照。

```sh
python3 tfmpairs.py trace samples/cmr10.tfm A V
python3 tfmpairs.py trace samples/cmr10.tfm 0x66 0o151 --json
python3 tfmpairs.py pairs samples/cmr10.tfm > pairs.csv
./verify.sh
```

第一条命令显示 A 与 V 的原始字宽，经过第 76 至 84 条指令，在文件偏移 1212 读出字距索引 7，值为设计尺寸的 −116509/1048576。第二条将 f 和 i 合为编码槽 12。原始固定点值以 2²⁰ 为分母；字形宽度与字距按字体设计尺寸计量。数值乘实际排字字号得到名义点数，TeX 最终还会换算成 sp。程序计数器和绝对字节偏移均从零开始。

字符参数接受十进制、0x 十六进制、0o 八进制、单字符或 `boundary`。单字符作编码槽的数值简写，数字字符请显式传槽号，例如字符 7 为槽 55。槽号的文字含义由所选字体编码决定。以 `--` 分开以减号开头的参数，例如 `trace samples/cmr10.tfm -- - -`。CSV 的 left、right 使用十进制槽号或 boundary；联字行另列替换槽、保留左字、保留右字和越过字符数。无规则是可查询的结果。读取失败、缺字或受检表指令损坏时返回 2，错误写到标准错误。

## 机制与验证

从 12 个大端表长求各表起点，由 char_info 的宽度索引和 tag 取到程序入口。入口可以间接跳转一次。每次比较失败按 skip + 1 前进，遇到终止或首次匹配即返回。按入口枚举时保留每个右槽首次出现的规则。左右边界可用独立的符号参数查询。校验覆盖头部、表长、字宽索引、跳转、核对范围内的字符引用与标准联字操作。输出表示一次字偶查询；联字生成后再与上下文继续处理的结果须交给排字引擎。工具只读取经典 8 位 TFM，字体轮廓、VF/OFM、表中其他字体参数的全面验证均在范围之外。

维护用例取自 accfonts 的旧字体重编码流程，先从 cmr10.tfm 提取属性，生成虚拟字体及新度量，再核对字体编码与联字。由此推断维护者需要追踪一个指定字偶；这里没有访谈或用时改善数据。样本的 k+a 在多个位置匹配同一个右字符。TeX 在 16 pt 记录的盒宽差是 −58254 sp，和首条规则一致。[accfonts 工作流程](https://ctan.org/tex-archive/fonts/utilities/accfonts) · [真实探针](evidence/probe.tex)

| 参照与接触方式（2026-12-01） | 采用的判据与差距 |
| --- | --- |
| [Knuth 的 TFtoPL](https://ctan.org/pkg/texware)，查阅第 11–13 节格式说明并运行 tftopl 3.3 | 属性表给出字形及其联字、字距指令；这里额外保留源字节和分叉轨迹。TFtoPL 另支持大量属性和诊断。 |
| [fontTools tfmLib](https://fonttools.readthedocs.io/en/latest/tfmLib.html)，阅读文档、源码并运行 4.61.1 | 其字宽、负字距和联字字典便于核对常见案例；k+a 在字典中得到后一个同键值。工具沿原程序查找首个匹配，可在探查记录中复核这处差异。 |
| [TeX82](https://ctan.org/pkg/knuth-pdf)，查阅字偶执行语义并运行 3.141592653 | 两对字的实排盒宽差独立于本解析器，提供精确对照。TeX 提供整段排字，本工具检查单步规则及文件位置。 |

## 文件与授权

`tfmpairs.py` 为入口和解析器，`tests/` 含功能与控制流测试，`evidence/` 保存示例与实测输出。登记目录名沿用 bdf-kerntable，输入格式为 TFM。编写和验证使用 Python、TeX Live、fontTools，以及测试先行和交付前核验技能。

P05 负责人完成 V0 的实排探针和 V1 的字偶追踪、整表导出。P07 独立初审发现损坏的字距值会被当作有效结果。主智能体在 V2 修正度量校验，并在 V3 实现改版前后的有效字偶比较。P09 独立复验了损坏字体的错误定位、指令重排和联字增删，确认初审问题已解决。[迭代记录](STAGES.md) · [P07 初审](reviews/p07.md) · [P09 复验](reviews/p09-retest.md)

`samples/cmr10.tfm` 是 TeX Live 自带的 Donald E. Knuth 原版字体度量，原名、字节保持不变。Knuth License 允许原样复制和分发，修改再分发须更名。源码、合成测试和示例说明由本项目编写。样本校验值和工具版本见[探查记录](evidence/v0.txt)。[cm-tfm 软件包](https://ctan.org/pkg/cm-tfm) · [Knuth License](https://ctan.org/license/knuth)

## 同编码字体的改版核对

运行 `python3 compare_pairs.py old.tfm new.tfm` 可输出增加、删除或变更的有效字偶及两版指令的字节位置。字距按设计尺寸的 2⁻²⁰ 单位比较；操作码及替换槽决定联字。字表搬家、等值字距索引变更、没有执行的重复规则都不应造成语义差异。对不同编码，应先取得两个字体间正确的字槽对应关系。本演示把样本 kern[7] 的 32 位整数增加 1024，再列出所有受影响字偶。[改动清单](evidence/changed-kern7.csv)
