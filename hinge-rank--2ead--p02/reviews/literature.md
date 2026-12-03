# P02 独立评审 · 研究问题与已有工作

2026-12-03 UTC，评审者 `/root/research_lit`，独立于作者和之前的单项评审。Linux / CPython 3.12.14。已读 P02 立项书、V3 的研究和核算代码。SHA-256 为 `hinge.py 851dd5c142262a18c852d3eb263fb1ca5b6ea91607ec173eb8d2a8ae44233633`、`rigidity.py d0bf3c5d7bd7f745191598b41b897609c12a6ad3b99b9450387ea7516656aff3`、`brace_study.py aa24b54cba26ef011fc96482904f87535d3b246cc07cb031209a1a602a7f5425`、`README.md 8a6d9cdb2d656834c587fdfc6a76405569af400f5a8c538e838250b8e13e4d8a`。

Jacobs 与 Hendrickson 在一般位置的二维框架上用 pebble game 识别独立约束。Connelly 讲义第 7–8 页明确定义杆长的一阶约束、平移及反对称线性运动。Cheng 等专门研究带孔方格框架加撑最小性。P02 在至多九个顶点上枚举子集求一般秩，并以有理数计算指定坐标处的雅可比秩。逐根加撑的两种增量及可重放见证是工具贡献。文献所述的一般刚性判据和带孔网格理论已有明确出处。[Jacobs 与 Hendrickson](https://doi.org/10.1006/jcph.1997.5809) · [Connelly 讲义](https://pi.math.cornell.edu/~connelly/Pitt-I.pdf#page=7) · [Cheng 等](https://adnan-sljoka.ca/wp-content/uploads/2018/04/chks_bracing_15.pdf)

从项目目录执行以下命令，两个结果文件均逐字节相同。

```sh
python -B study.py > /tmp/2ead-lit-p02-study.json
cmp /tmp/2ead-lit-p02-study.json evidence/study.json
python -B brace_study.py > /tmp/2ead-lit-p02-brace.json
cmp /tmp/2ead-lit-p02-brace.json evidence/brace-study.json
python -B hinge.py examples/recovered-rank.json --brace C D
python -B hinge.py examples/triangle.json --move C 1 0
```

反例把两个问题分开。五点 K4 加叶点有 7 根杆，一般秩只有 6。坐标共线的三角形一般秩 3，实际秩 2，恰有一个内部速度维度。恢复案例加 C–D 后一般秩仍为 5，坐标秩从 4 升至 5。一般位置秩是单图的上界；两个不同图的秩分别取差，不保留上界的强弱关系。四个固定布局的 768 项与精确重算及代数证书一致，三点共线布局有 3 个仅实际秩增加的候选。若任一报告的速度不能逐边保持一阶长度或是欧氏平凡速度，该证人即失效。[固定与随机小图](../evidence/study.json) · [逐布局统计](../evidence/brace-study.json)

**结论**　在声明范围内获得支持。本项研究回答平面无支点框架的瞬时约束问题。研究把工况频数限定在选取的八例或四个布局，且对共线三角形解释了线性化和有限运动的差异。研究问题、先例归属与适用范围审查通过。
