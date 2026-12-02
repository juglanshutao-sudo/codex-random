# 需求、参照与材料来源

形式系统课及工具评测中的一个具体问题是，给出重写规则与初始词后，如何向别人展示两个分支会汇合，或证明出现了次序依赖。CoCo 2019 的 SRS 类别明确要求确定答案后附人能理解的论证，还接受未确定答案。这里以这一公开流程为需求证据，无用户访谈数据。[CoCo SRS 类别与例题](https://project-coco.uibk.ac.at/2019/categories/srs.php)

|实际阅读|参照支持的行为|本项目中的取舍与差距|
|---|---|---|
|[CoCo SRS 类别和官方例题](https://project-coco.uibk.ac.at/2019/categories/srs.php)，阅读规范与两个示例|区分 YES、NO、MAYBE；第一个例题用两个不能相交的分支解释 NO|提供三态结果、起点、规则位置与完整推导。已运行其中 f(f(x)) → g(x) 的字面串等价形式 ff → g。CoCo 的基本 TRS 格式、一阶术语和可增长度的第二例超出本机输入模型。|
|[GAP KBMAG 手册第 2 章](https://gap-packages.github.io/kbmag/doc/chap2.html)，阅读 2.4、2.5、2.7、2.9|可设方程、重叠长度等限制，补全后使用正规形。提前停止会削弱能够声称的性质|检查原始规则的全部对齐，限制与披露每路词数。支持单词约化路径。未实现方程定向、补全或约化自动机。|
|[libsemigroups 的 Knuth–Bendix 辅助接口](https://libsemigroups.github.io/libsemigroups/group__knuth__bendix__helpers__group.html)，阅读 by_overlap_length、is_reduced、redundant_rule|按重叠长度处理候选，显式关注子词包含与规则冗余|保留内部包含、两端和重复位置，能够指出最小反例的具体字符区间。没有冗余规则删除或工业规模的索引。|

以上外部工具仅阅读一手文档，没有安装或执行其二进制。CoCo 规则的数学实例按字符串记号重新表述，其他规则、代码、测试和证据均为本项目原创或本机生成。项目以 MIT 许可证提供，外部网站文字及软件按其各自条款使用。

V3 另读 [IsaFoR/CeTA 的认证器说明](https://isafor-ceta.uibk.ac.at/)，其中介绍由独立工具复核自动生成的合流或不合流证明，并列出以临界对得到局部合流的方法。本项目采纳证明搜索与证明检查分开的工作方式，自行实现短证书格式与逐步回放。仅阅读文档；这里的 Python 检查器没有 Isabelle/HOL 证明，亦未实现外部 CPF 交换格式。
