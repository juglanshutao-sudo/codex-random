# 工艺依据与取舍

| 资料 | 已记录的具体参照 | 本作业的对应与差距 |
|---|---|---|
| Heidelberg Prinect《Colour and Quality》 | 印刷控制条和特性曲线用于跟踪不同印刷条件下的网点扩大，印刷校准和线性化分工明确。 | 每张样张收纸白和实地，两批记录纸张、筛网、墨、测量条件与批号，用于复印配对。现场仪器、制版机线性化及条件漂移的实际测定仍由车间负责。[资料](https://www.heidelberg.com/global/media/en/global_media/products___prinect/products___prinect_topics/pdf_1/color_quality.pdf#page=17) |
| Esko Curve Pilot Press Fingerprinting | 单曲线和多墨色曲线集分别服务不同作业。 | 本作业为一个过程色输出一张有原稿输入和制版输入的曲线，拒绝跨墨色混测。CSV 是可复核的开放节点表；未测试 Esko 导入或输出专有曲线集。[资料](https://docs.esko.com/docs/en-us/curvepilot/21.03/userguide/en-us/common/cup/concept/co_cup_fingerprintingWithCurvePilot.html) |
| TAGA 柔印过程阶调比较研究 | 文献实例在 50% 原稿处印出 80%，目标为 68.7%。 | 样例使用这个中间阶关系，另行设定其余节点、环境和密度，以非线性目标演练。用户在一个文件看到阶梯、目标、版输入和下一批实读。其余曲线及模拟复印不是文献实测。[资料](https://www.printing.org/docs/default-source/taga-abstracts-%28member-only%29/t200187.pdf#page=3) |

工艺需求来自 Heidelberg 对控制条与试印校准的操作描述。工程目标是让现场已有的密度 CSV 能回算下一次试印，并保留可追溯的复测判据。参照来自批次已读的公开资料，未运行原厂软件，也未取得客户试用证明。
