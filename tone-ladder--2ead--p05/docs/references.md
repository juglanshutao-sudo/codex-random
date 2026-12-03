# 工艺依据与取舍

| 资料 | 已记录的具体参照 | 本作业的对应与差距 |
|---|---|---|
| Heidelberg Prinect《Colour and Quality》 | 印刷控制条和特性曲线用于跟踪不同印刷条件下的网点扩大，印刷校准和线性化分工明确。 | 每张样张收纸白和实地，两批记录纸张、筛网、墨、测量条件与批号，用于复印配对。现场仪器、制版机线性化及条件漂移的实际测定仍由车间负责。[资料](https://www.heidelberg.com/global/media/en/global_media/products___prinect/products___prinect_topics/pdf_1/color_quality.pdf#page=17) |
| Esko Curve Pilot Press Fingerprinting | 单曲线和多墨色曲线集分别服务不同作业。 | 本作业为一个过程色输出一张有原稿输入和制版输入的曲线，拒绝跨墨色混测。CSV 是可复核的开放节点表；未测试 Esko 导入或输出专有曲线集。[资料](https://docs.esko.com/docs/en-us/curvepilot/21.03/userguide/en-us/common/cup/concept/co_cup_fingerprintingWithCurvePilot.html) |
| TAGA 柔印过程阶调比较研究 | 文献实例在 50% 原稿处印出 80%，目标为 68.7%。 | 样例使用这个中间阶关系，另行设定其余节点、环境和密度，以非线性目标演练。用户在一个文件看到阶梯、目标、版输入和下一批实读。其余曲线及模拟复印不是文献实测。[资料](https://www.printing.org/docs/default-source/taga-abstracts-%28member-only%29/t200187.pdf#page=3) |

工艺需求来自 Heidelberg 对控制条与试印校准的操作描述。工程目标是让现场已有的密度 CSV 能回算下一次试印，并保留可追溯的复测判据。参照来自批次已读的公开资料，未运行原厂软件，也未取得客户试用证明。

## V3 复核

重新查阅三项立项参照。Heidelberg 第 3.5 节将纸白校准、实地和网点密度联系到印刷阶调；Esko 的单条曲线流程明确要求导入控制条读数并选择印刷目标；d’Andrea 在 TAGA 第 189 页用 50%、80%、68.7% 讲解传统补偿流程。该文同时讨论 SCTV。本项目仅使用 Murray–Davies；示例中的 80% 是文献为解释机制给出的关系，不能充作本项目机台原始观测。[Heidelberg](https://www.heidelberg.com/global/media/en/global_media/products___prinect/products___prinect_topics/pdf_1/color_quality.pdf#page=32) · [Esko](https://docs.esko.com/docs/en-us/curvepilot/21.03/userguide/en-us/common/cup/concept/co_cup_fingerprintingWithCurvePilot.html) · [TAGA](https://www.printing.org/docs/default-source/taga-abstracts-%28member-only%29/t200187.pdf#page=3)

X-Rite 在密度指南中建议间隔一定时间从多张纸上读取同一位置，考察机台变动。V3 因此让操作者看到省去每张纸后实际会导出什么制版值。资料没有给出普适的安全阈值，工具保留变化幅度与样张原名，使用者按工艺容差判断。[X-Rite, Understanding Graphic Arts Densitometry](https://www.xrite.com/-/media/xrite/files/literature/l7/l7-000_l7-099/l7-093_understanding_densitometry/l7-093_understanding_densitometry_en.pdf#page=4)

另查阅 Dharavath 与同事的两组实际胶印实验。各组测量 278 张；表 2 报告 50% 黑阶的网点扩大，植物油墨均值 23 个百分点、标准差 1，溶剂型油墨均值 25、标准差 2。这是两种油墨及汇总统计，无法复原独立样张及相应纸白、实地、各阶密度；因此未将它重造为本程序的基准/复印数据。可独立重演的行业输入取自 CGATS TR 006 的特性表，保留其表征数据身份。厂内实测的逐张密度与补偿后的复印仍未取得。[公开实验表 2](https://scholar.lib.vt.edu/ejournals/JOTS/v35/v35n2/dharavath.html) · [行业参考数据说明](../examples/gracol/README.md)
