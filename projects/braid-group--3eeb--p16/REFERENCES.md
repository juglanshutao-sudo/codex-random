# 查阅记录

查阅日为 2026-12-01 UTC。叙述、脚本与算例均为本项目原创，未收录外部代码、图像、数据或论文全文。以下链接指向各自著作权人的出版物。

| 参照与查阅位置 | 实际看到的做法 | 本项目吸收与差距 |
| --- | --- | --- |
| Vladimir Shpilrain，《Representing braids by automorphisms》，§1，Theorem A | 给出 Artin 正交叉的两项替换，并证明包含标准情形在内的一族表示忠实。 | 取 k=1 及论文相同符号，基于定理解释为何相同映像能推出相同辫。程序只求标准表示。 [论文](https://arxiv.org/abs/math/0203167) |
| SageMath，Groups 手册，Braid groups 开头的自由群作用示例 | 学习者建立同秩自由群，对一项基元、逆基元和未受影响的基元逐个计算。 | 沿用可逐项手验的课堂工作流，默认用第一项分歧定位反例。Sage 的自由元乘辫使用右作用；与本文函数复合约定对照复合词时，要逆序输入交叉，保留各项符号。 [手册](https://doc.sagemath.org/html/en/reference/groups/sage/groups/braid.html) |
| Jean Michel，GAP3/CHEVIE，章 89，开头 PrintGarside 实例 | 同一辫可打印左贪婪正规形或再次输入计算机的表达式，示例演示取逆及乘方。 | 保存陈述的原始两词及可重放的见证。本项目展示扩展后的自由群字，长词的表示规模可能远大于 Garside 正规形。 [手册](https://webusers.imj-prg.fr/~jean.michel/gap3/htm/chap089.htm) |
