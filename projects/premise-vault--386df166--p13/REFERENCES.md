# 方法来源与参照差距

1. J.-L. Guigues 与 V. Duquenne 的 1986 年论文从二值数据研究最小蕴含族，提供本项目的数学目标。我们的验收分别检验前件确为伪意图、规则生成全部真蕴含、删除整条规则有损失。比较限于有限二值情境。[原论文与出版信息](https://www.numdam.org/item/MSH_1986__95__5_0/)
2. fcaR 官方工作流从 FormalContext 提取规范基，并对属性集求闭包。该实例支持“从表到基、再解释一组属性”这一教学工作流。本文档把步骤落实到一个离线 CLI，并在每步输出前件与新增属性。fcaR 涵盖更丰富的规则运算，文档也演示 NextClosure；直接扫描所有子集在初版留下了可量化的计算差距。[fcaR 官方教程](https://cran.r-project.org/web/packages/fcaR/vignettes/implications.html)
3. conexp-clj 项目文档给出从 CSV 计算规范基的用例。我们采用可手查的二值 CSV，以可重复的规则 ID、行号和反例属性支持教学核查。其完整概念格、探索算法和可视化超出此 CLI 范围。[conexp-clj 项目与教程入口](https://github.com/tomhanika/conexp-clj)

三个参照用于确认数学定义、既有工作流和设计取舍。项目未运行 R 或 Clojure 作为验证器，实际交叉核算使用独立集合枚举。示例档案是演示数据。专门针对本 CLI 的用户访谈、性能优于参照工具等主张没有测量依据。
