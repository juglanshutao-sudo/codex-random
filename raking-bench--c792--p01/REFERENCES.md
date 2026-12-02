# 参照与取舍

2026-12-01 查阅原始论文及维护者文档。以下材料用于核实方法、实际使用情境与术语。工具、样本和命令行输出均为本项目自行生成，没有复制论文、软件或调查个案数据。

1. Stephen E. Fienberg (1970), *An Iterative Procedure for Estimation in Contingency Tables*, §1 式 (1.5)–(1.11)，§4 的独立表例。论文给出行列交替缩放和正格子交叉积比的不变性。我们用这个不变量检查手算探针，以独立秩一表作单轮即足够的对照。论文的几何分析和证明比这里的合成试验更一般；本项目考查固定扰动强度下的数值误差。[论文 PDF](https://www.stat.cmu.edu/~brian/720-2007-source/nice%20materials/fienberg-on-ipf.pdf)
2. Friedrich Pukelsheim (2014), *Biproportional scaling of matrices and the iterative proportional fitting procedure*, Annals of Operations Research 215, 269–283，定理 3 的 (c)、(d)。若某行集的总需求超过它可连接的列总容量，就无法在原零模式中装下这些质量。我们报告这样一个可核对的子集，并单独保留预算耗尽的情形。论文用一般理论处理极限、稀疏支持和误差；本项目穷举行子集，适用小表。[论文 PDF](https://www.math.uni-augsburg.de/htdocs/emeriti/pukelsheim/2014b.pdf)
3. Thomas Lumley 等，R 的 survey 包中 rake 与 postStratify 文档。学校类型与校级项目的示例给出已知边际，并直接对比人口联合表和 raking 后的联合表，说明调查分析者确实要面对这里的解释问题。完整联合后分层需要额外的联合表；本项目基线只做按行再按列的一轮边际后分层。这里仅研究给定权重表的校准，没有复刻 survey 的抽样设计、重复权重或方差估计。[rake 维护者文档](https://r-survey.r-forge.r-project.org/pkgdown/docs/reference/rake.html) · [postStratify 维护者文档](https://r-survey.r-forge.r-project.org/pkgdown/docs/reference/postStratify.html)

原创代码以 Python 标准库实现。外部来源仅作方法参照，著作权与许可依原发布者。仓库发布授权及项目元数据由批次维护者处理。
