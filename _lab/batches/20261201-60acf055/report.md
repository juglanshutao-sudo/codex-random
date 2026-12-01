# 批次 20261201-60acf055

本批从 main 的 36bfbe02 启动，读取根目录说明书 v3 第 0–15 节、设计分支及附录 A、C。当前执行主机 Linux x86_64，使用 Python、GCC、Go、Node、FFmpeg、Chromium，未使用外部付费服务或实物。初始 checkout 与索引干净，根目录没有 AGENTS.md。唯一局部说明位于其他团队的独立项目目录。

[立项与备选记录](proposals.json) 保存输入输出、困难、验证方法和参照。共同登记分支为 lab/coordination，工作分支为 lab/20261201-60acf055。五个筹备任务分别调研科学、需求、创作、系统与历史目录。宿主并发上限为主智能体加六个子任务，各项目负责人按波次独立工作。主智能体串行处理批次 Git 写入。

## 登记与验证进展

协调分支接纳了全部 16 个槽位：十二项登记见 85ea44a71efcf7d94ab8ed7d95e9bee61cefc72d，随后四项见 369d2f4f36c263fe0c0fad0b79d75b5e7a3204c1。两次均从远端读取并逐文件核对。并发登记前后曾发现重复的 APNG 处置、VCD 驻留、时间差约束和形式概念格等方案，已让位于较早登记的团队，重新选择机制。

P01–P07 已形成冻结的可运行 V1，其中 P01–P04 各有三份独立评审。P05 与 P06 已交叉评审，P05 修正跨站误归属后已冻结 V3 待复验。P08–P10 已派发。各阶段精确提交见 [快照回执](receipts/)，缺陷与命令见 [评审记录](reviews/)。此检查点合格交付为 0/16，探索与需求的合格数各为 0。

历史目录筹备任务曾扫描 63 个旧作。随后 main 已建立全局生成器，整合检出 3c4a223 中核对 288 个条目，涵盖全部 225 个项目元数据目录。本批选择在最新 main 上复用该生成器。

| 槽位 | 项目 | 类别 |
| --- | --- | --- |
| P01 | spin-window | F |
| P02 | restart-horizon | F |
| P03 | crofton-gauge | F |
| P04 | alarm-runlength | F |
| P05 | epoch-ribbon | C |
| P06 | wellhead-compass | C |
| P07 | catchcan-ledger | C |
| P08 | strata-witness | C |
| P09 | carbon-escrow | B |
| P10 | slit-orchestra | A |
| P11 | two-mouths-at-closing | A |
| P12 | candle-invoice | B |
| P13 | binder-trace | G |
| P14 | shannon-ledger | G |
| P15 | lift-pyramid | G |
| P16 | hemisphere-topology | G |

## 复原

从上述工作分支读取本文件和立项资料，再检出协调分支中 registry/20261201-60acf055 的最新记录。保留批次号、槽位及已登记事件。先清点源码、证据和评审绑定版本，再调度待完成职责。
