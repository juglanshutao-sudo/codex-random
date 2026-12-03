# P07 同引辨名室 · 冻结版独立终审未通过

批次 20261202-513aa26c7a；审查人 /root/practical；被审提交 `681795f9e58c2b7cd44c601f3e2ea45cee82dbf9`。从提交单独导出并运行。环境为 Linux x86_64、Python 3.12.14、Pandoc 3.1.11.1 含内置 citeproc。检查 lens.py 的 read_name、comparison_vector、change、analyze、两份 CSL 和新粒子矩阵。

首轮作者严格前缀与 J/J. 两例已关闭。长作者表真实显示第四名 Wu，录入点号差异时两条均显示 J. Cole。两种样式和重开路径实跑一致。作者 16 项测试通过，544 个引文的既有粒子矩阵重跑完成。第一位作者等官方样例的说明在其测试范围内成立。

**仍有一个固定 editor 样式的可复现差异。** 两条 2020 年作品都是 Li Wu 领衔、Raj Singh 第三作者。第二作者分别为 Jane Meer 与 Jan van Meer，其中 van 编码为 non-dropping-particle。CLI 初排都为 Wu et al. 2020，随后只记录一次 add-author，分别结束于 Wu, Meer, et al. 2020 和 Wu, van Meer, et al. 2020。使用相同原始 CSL-JSON、选择和随附 editor.csl 直接运行 Pandoc，两条依次显示 Wu, Jane Meer, et al. 2020 和 Wu, Jan van Meer, et al. 2020。书目标题 a/b 已与规定排序相同。工具成功退出，但正文标签和导出的因果解释少显示了给名展开。这属于明确支持的结构化非省略粒子、三位作者及相同首字母的普通输入。

保持输入不变只将 van 改为 dropping-particle，editor 与 Pandoc 的两条引文均吻合；两组输入的 suffix 样式也吻合。修复验收应以正常入口重跑这个对照，要求两行最终标签及相应字段级消歧轮次一致，再测换序和修订影响。通过范围为已关闭的首轮问题、两套样式的既有参照书目和上述三个命中的新对照。本冻结点暂不可签发整体通过。本次未在实际编辑部或文献管理器里运行。

复验命令（项目根）：

```sh
python3 -B reviews/probe-practical.py
python3 -B -m unittest discover -s tests -v
python3 -B tests/particle_matrix.py
python3 -B reviews/probe-final-practical.py
```

[首轮及作者矩阵重跑](baseline-final-practical.txt) · [独立最小反例](probe-final-practical.py) · [四次 CLI/Pandoc 比较与实际轮次](probe-final-practical.txt)
