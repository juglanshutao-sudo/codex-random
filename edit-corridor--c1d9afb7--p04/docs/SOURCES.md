# 参照、差距与材料权利

查阅日期为 2026-12-01 UTC。实验重新实现前缀动态规划与移动带宽，并生成全部测试数据。仓库没有复制参照的代码、论文、图片或测试集。

| 参照与实际查看材料 | 对项目的具体影响 | 能力边界 |
| --- | --- | --- |
| Wagner 与 Fischer，1974，JACM，查看论文 §4 定理 2。[论文 DOI](https://doi.org/10.1145/321796.321811) · [可读论文](https://computingbiology.github.io/docs/wagner1974.pdf) | 将其三邻居前缀递推用作完整基线，保留两行，仍访问所有内部格。 | 实验固定单位成本，返回数值，不回溯编辑路径。 |
| Ukkonen，1985，Information and Control，查看出版商摘要。[出版页](https://www.sciencedirect.com/science/article/pii/S0019995885800462) | 距离较小时可受益的研究路线促成固定阈值实验，并要求全宽负对照。 | 此处固定带宽实现；论文还研究随实际距离变化的算法。项目是可复现比较，无原创算法优先权主张。 |
| Apache Commons Text，查看官方 LevenshteinDistance 源码的 limitedCompare、边界索引及数组分配。[官方源码](https://commons.apache.org/proper/commons-text/apidocs/src-html/org/apache/commons/text/similarity/LevenshteinDistance.html) | 核对阈值相等、越界、交叉行边缘；针对实际行槽区别，直接按跨度分配。 | Apache 实现分配短串长度量级数组；本实现按带宽分配。仅阅读其源码，本实验没有运行或比较 Java 性能。 |

论文版权各归其权利人，Apache Commons Text 采用 Apache License 2.0。上述链接仅作参考。本目录自编的 Python 源码、合成输入、输出与文档按 [MIT 许可](../LICENSE) 提供。运行依赖为 Python 标准库，未随项目分发。实际使用 Python unittest、argparse、JSON、SHA-256 与 test-driven-development 工程工作流。
