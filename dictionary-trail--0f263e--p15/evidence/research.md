# 实例查找与字典证据 · 2026-12-02、2026-12-03

| 实际查阅的成果与范围 | 直接事实 | 本项目采用、比较和边界 |
|---|---|---|
| [GHC User’s Guide §6.8.8](https://downloads.haskell.org/ghc/latest/docs/users_guide/exts/instances.html)，开头两头相交的例子与 §6.8.8.3 终止条件 | 默认按头选择。C Int Bool 同时匹配 A/B，C Int Char 只匹配 A。上下文不参与该步。 | 将两个头和目标转录进 ghc-overlap.json，省略原文抽象上下文，另用可解与缺失前提检验同一规则。没有重叠 pragma、类型族和超类。 |
| [Mark P. Jones, Typing Haskell in Haskell](https://web.cecs.pdx.edu/~mpj/thih/TypingHaskellInHaskell.html)，byInst / entail、L391–407 | matchPred 得到替换，实例前提在替换后成为递归子目标。论文在排除重叠的环境中把成功归结为布尔蕴含。 | 借用匹配/代入语义，增加逐节点输出、重叠诊断和显式选择。没有上下文推断或完整 Haskell 类型检查。 |
| [Mark P. Jones, Qualified Types, ch. 7](https://doi.org/10.1017/CBO9780511663086.008)，在线公开章节概述及 §7.2 的范围说明 | 字典值是实现 Haskell 类型类的方式，章节还讨论具体实现的优化。 | 证据表示为有序子字典的构造项；读者可检查目标对应的实例和每一项前提。只产生符号字典，不执行类方法，也未评估运行时字典性能。 |

**实际工作流输入。** 类型系统课程读者常需核对手册中选择哪个实例的例题，这是对教学用法的推断。直接观察是手册给出了可转录的两个实例头、一个歧义目标、一个唯一匹配目标以及预期结果。示例和测试重放两个目标。没有访谈、使用人数或性能需求数据。邻近的 clause-kiln 关注关系查询；本项目以固定地面目标开始，产物是经独立核对的实例字典树。

**许可与依赖。** 源码、其余教学输入和测试为本项目编写。手册例题只转录匹配所需的两个抽象头，输出由本项目生成。来源链接供核查，无外部程序、运行时服务、额外包或复制的实现代码。

**V3 追加查阅。** [GHC User’s Guide §6.8.8.5 Overlapping instances](https://downloads.haskell.org/ghc/latest/docs/users_guide/exts/instances.html#overlapping-instances) 给出通过单向替换判定一个头是否严格更具体的方法，并说明自动淘汰候选还取决于重叠标记。V3 仅把双向包含测试作为解释层，区分严格更具体、变量改名等价和不可比较。解算仍保持原有默认规则；每一位候选都能显式试选并核对后续前提。
