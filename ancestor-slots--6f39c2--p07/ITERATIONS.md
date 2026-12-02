# 迭代记录

## 问题与依据

2020-10-04，Gramps 用户 PLegoux 在看到按代统计后继续追问究竟哪些祖先重复。2025-03-26，同帖的 jcsaaver 又提出按不同传承路线数排序的需求。此工具一次选择一个起点，展示身份、总数、分代分布和可复核的行号。[原始讨论](https://gramps.discourse.group/t/pedigree-collapse/782)

| 参照 | 实际能力 | 本项目针对的空缺 |
| --- | --- | --- |
| Gramps 的 Duplicate ancestors of person 筛选（论坛解答） | 找出一个起点的重复祖先 | 本工具随名单输出两条家庭链和原始文件行号。 |
| Ancestor Fill Report | 项目源码按代合计出生关系的已知位置和不同祖先数，报告中提供理论数及重合比例 | 本工具给出跨代身份和证据，并能检查采用不同关系范围后留下哪些记录。 |
| FamilySearch GEDCOM 7.0.18 | 区分 INDI.FAMC 与事件下 FAMC，定义 PEDI、STAT、空指针、家庭角色和采养参与角色 | 交换规范定义来源和语义；本工具据此执行指定人物的路径计数。 |

直接查阅了 [Gramps 讨论及其筛选器答复](https://gramps.discourse.group/t/pedigree-collapse/782)、[Ancestor Fill 实现](https://raw.githubusercontent.com/gramps-project/addons-source/maintenance/gramps60/AncestorFill/AncestorFill.py) 和 [GEDCOM 规范](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html)。[Ancestor Fill 说明入口](https://www.gramps-project.org/wiki/index.php/Addon%3AAncestor_Fill_Report) 在查阅时返回 403，比较依据为官方源码的 apply_filter、write_report 和论坛中的实际样例。

## V0 · 最小反例

在实现格式读取器前，用三个手绘有向图和三代上限检验去重规则。全局 seen 与逐条路径回看使用同一输入和相同深度。在菱形图中，全局去重只数到 C 一次，手工答案是两次；在长短两支会合的图中它漏掉第 2 代的 C；在引用环中，根 A 以上的同一条路径实际返回既有人物。逐链判定通过三个案例。采用独立有向环预检，随后按代累加到达次数，以免在多路径图中完整展开所有链。[完整脚本及输入](evidence/v0_probe.py) · [原始结果](evidence/v0-result.json)

## V1 · 文件到审阅链

实现 UTF-8 GEDCOM 7 层级解析、人物清单、家庭类型选择、同代及跨代重复、带原始行号的两条见证、环诊断和文本/JSON 输出。每代对同一终点只保留两个路径样本，路径数使用 Python 整数累加。所有数据与姓名为本项目虚构，源码、夹具和测试为独立编写，未使用外部代码、真实个人档案或第三方运行依赖。实测工具为 Linux 上的 Python 3.12.14、unittest、hashlib 和 json。

验收门槛为四代手算表完全一致、每位重复人物两条不同链逐行回指成功、跨代 E 展示第 2 及第 3 代见证、闭环文件只返回环错误、错误输入无部分报告。另以 24 个固定种子的九节点 DAG 暴力枚举所有路径，与分代汇总的名单、总数和见证比较；压缩图 60 代应精确得到 2⁶⁰ 条路径。10 个测试通过。对示例的不同关系范围，第 1–3 代已知位置数为默认 2/4/1、仅 BIRTH 2/2/1、全部 3/4/1。不同范围使用同一份输入。[测试](test_ancestor_slots.py) · [测试运行记录](evidence/v1-tests.txt)

可从项目根目录执行 README 中的三个验证命令。结果受数据录入方式影响：家庭角色不会证明遗传亲子关系；祖先链若只写在扩展事件中，无法凭它建立可遍历的 FAMC。一次报告只处理一个起点。

## V2 · 修正家庭关系的来源检查

V1 独立复查构造了一个没有 PEDI 的家庭关联，另有 ADOP 事件将其限定为收养。如果该事件的 FAMC 写成未定义家庭，旧读取器忽略此关联并在默认范围多算两人。现在在解析后统一核对 FAMC、ADOP.FAMC 和 FAMS 的非空指针；同一输入返回 2，并准确标注 ADOP.FAMC 自身行号。另一例缺少父母的 FAMS 反向链接，原先仍计数且无提示。现在保留已记载的正向路径，在家庭审阅中补上对应角色、行号、人物和缺失的家庭指针。[按独立挑战重跑的原始输出](evidence/v2-challenge.txt) · [11 项测试](evidence/v2-tests.txt)

## V3 · 按序号调出任意路径

身份筛选器回答“哪些人”，Ancestor Fill 表回答“每代多少”，V1 从重复祖先中抽取两条见证。在文件审阅时，第 3 条及之后的路径也可能包含要核对的家庭记录。新增 trace 命令：从目标按剩余代数反向累积路径数量，用此数量跳过不包含所选序号的分支，每次只构造所选的一条完整路线。申请的序号在当前文件、规则、目标和代数内确定。支持同人经不同家庭条目出现及不同长度的路线。最坏情况下，代数 G、选入边 E、可达人数 V，反向计数需要 O(GE) 时间和 O(GV+E) 个计数或边，整数精度随实际总数增长。

对照使用同一家谱上的完整深度优先枚举，与直接序号检索分别对比第 1、约三分之一、中部及末条路线。第 4、8、12、16 代分别有 8、128、2048、32768 条到达目标的路线，四个索引在每个深度都逐人相同。第 80 代有 2⁷⁹ 条路线，在跳过完全展开的情况下，四条路线逐人符合由二进制分支构成的独立闭式解。另以 24 个随机 DAG 比较每个实际可达祖先在每代的每一个序号，并专测同一父母通过两个家庭出现的情形。13 项测试通过。计时仅描述该合成家谱和运行机器；小树完整枚举开销较低。没有用 80 代案例估算暴力枚举的运行时间。[原始计时和序号](evidence/path-comparison.json) · [比较脚本](evidence/compare_paths.py) · [测试记录](evidence/v3-tests.txt)

## 规格致谢

GEDCOM 规范使用 Apache 2.0；Gramps Addons 的 Ancestor Fill 实现使用 GPL，以上链接仅用于功能对照。GEDCOM 原文指定的署名如下。

> This work comprises, is based on, or is derived from the FAMILYSEARCH GEDCOM™ Specification, © 1984-2026 Intellectual Reserve, Inc. All rights reserved.

[GEDCOM 使用条款](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html) · [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)
