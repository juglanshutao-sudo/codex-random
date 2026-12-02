# 器材台设计

器材室用序列号交接实物，用不可拆分的套件预约。一次操作在 SQLite 的 BEGIN IMMEDIATE 内重建当前状态、验证、追加完整命令及派生状态事件并提交。预订与保管分别计算。占用为 [开始,结束+器材清洁分钟)，相邻端点可共享。未返还的实物一直阻止再次领取；预计按时返还时允许排后续班次。实际归还重新计算清洁结束；损坏、晚归清洁冲突使受影响的整笔未领取预约重新排队，释放的其余成员可供其他单使用。按登记顺序检查所有可满足的候补，允许无关器材先行。柜台操作时钟不得倒退。调整只追加事实，失败绝不改变原预约及证据。

终端采用命令帮助与结构化 JSON 收据。不同工作流比选：日历网格难以表示未归还，库存表无法解释改期，逐笔交互向导不易复现，命令收据和按序审计支持现场排查与脚本重放。维修与清洁分开记录。本地单柜台信任模型，不涵盖跨地点、权限认证与通知。

## 读过的官方需求材料

- Snipe-IT《Inventory Basics》，读 Asset Tags、Checkin/Checkout 及状态表。单件以唯一号追踪，借给人后须先归还才能再分配，维修中的器材不能部署。这里另外处理将来时段的预约及套件。https://snipe-it.readme.io/docs/overview
- LibreBooking 管理手册 Resource Configuration、Blackout Times，以及 Installation 中 sendwaitlist 作业。逐资源缓冲时间与不可预约时段应影响匹配。该手册作业通知空位，我们在同一提交内分配并记录晋升。https://librebooking.readthedocs.io/en/latest/ADMINISTRATION.html 和 https://librebooking.readthedocs.io/en/latest/INSTALLATION.html
- Cheqroom《How To: Create and Manage Check-outs and Check-ins》，读预约转借出、按件验收与关闭条件。部分归还后保留未归还件的借单，返还时可记录损坏。本项目绑定具体序列号，另算清洁完成时间。https://knowledge.cheqroom.com/helpcenter/how-to-create-and-manage-check-outs-and-check-ins

以上为官方工作流资料，权利归各站作者。仅转述，未采用代码、图片、文字模板或商标素材；不假定网页内容采用其软件许可证。

## V0 冻结验证

用一份真实 SQLite 文件及独立连接验证失败改期：事务先写临时调整事件，再模拟套件碰撞。重新打开后原有预约事件应逐字节保留，失败操作应无残留。若未通过，不开发报表或导入功能。V1 再检验业务状态机与进程级竞争。
