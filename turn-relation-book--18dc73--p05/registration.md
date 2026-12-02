# P05 路口转向证词 · Turn Relation Book

负责人 P05。为 OSM 地图数据校对者提供离线 CLI。用户输入 OSM XML 与路口节点 ID，看到每条有向进入边与离开边的组合、受支持关系给出的结论、原始关系 ID 和断链或方向问题，可导出 CSV 交付复核。首选给出「当前条件下未被已求值关系禁止」而不是「交通法规允许」的肯定说法。主要技术风险是条件或车型专属规则被误当作普适规则，以及同一 way 内的掉头和直行混淆。

## 需求与实际查看的参照

- OSM Inspector 的转向限制工作说明列出缺失成员、断开 from/via/to、混用 via 成员等人工修图步骤。直接观察是校对员须定位具体 ID 并查上下文，项目假设是给每个坏成员及转移行附 ID 可缩短回溯。[Inspector 说明](https://wiki.openstreetmap.org/wiki/OSM_Inspector/Views/Turn_Restrictions)
- JOSM 验证器的 Turn-restrictions 表分别列出角色缺失、未在端点相接和 oneway 方向问题。以这些实际检查为验收参照，同时将转移矩阵存为可 diff 的 CSV。仅查阅官方文档，未运行桌面编辑器。[JOSM Validator](https://josm.openstreetmap.de/wiki/Help/Preferences/Validator)
- Osmium 的 check-refs 手册明确指出地图切片会丢失对象，-r 选项才检查关系引用。保留 relation ID 和所缺引用，区别于对整个提取文件给出一个错误总数。仅读手册。[osmium check-refs](https://docs.osmcode.org/osmium/latest/osmium-check-refs.html)
- OSM 社区规范区分 no、only、via-way、no_entry/no_exit 多成员与车型/条件标签。这些规定用于定义运算域和跳过策略。[Relation:restriction](https://wiki.openstreetmap.org/wiki/Relation:restriction)

2026-09-06 的温哥华讨论记录了修图者如何逐节点整理限制，并询问同一入口多个 only 的相互作用。答复指出不能把它们当作任一出口均可的并集。这里将目标不同的两条 only 作为待复查矛盾，逐行列出支持与排除证据。它直接支持具体需求，不用于推定用户量。[社区原帖及回复](https://community.openstreetmap.org/t/is-it-ok-to-have-multiple-only-turn-restrictions-from-the-same-way/147356)

## 设计、验收与先导结果

只求值常规机动车、固定无条件、单个 via-node 的 no/only 转向。先索引路段有向相邻边，再按 from/via/to 建立可检查的关系证据。只对同一进入边的候选出口应用 only 集合，记录相冲突的 no。保留同一 way 折返的边端点证据。车型、时段、via-way、非标准成员和断裂情况需独立交代；不生成修图编辑或导航指令。依赖 Python 3.10+ 标准库，所有核查在本地运行。

验收包括真实四向路口一份、手绘三岔口 only/no 转移矩阵、单向反向、同 way 掉头、断链及条件跳过。输出须确定，CSV 通过同一入口重放。多条 only 目标矛盾及 only 与 no 直接冲突、资料缺失情况下的限定口径是重点复查项。

V0 先导只查「两个真实关系的四个 way 角色是否都能由真实 XML 关联到路口端点」。下载公开地图切片后保留该路口四条 way、引用节点和 via 为该节点的关系，清理可识别编辑者的元数据。四个检查均为 True。原始输出在 evidence/v0.txt，用 python evidence/v0_probe.py 重跑。该试验尚未计算完整矩阵。数据 © OpenStreetMap contributors，ODbL 1.0。远端登记由批次主负责人负责。
