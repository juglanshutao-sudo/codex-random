# 本批开发检查点

本页按开发时序保留历史状态。各项目的最终结论、复验版本及运行入口见[批次交付报告](report.md)，远端整合位置见[保存回执](delivery.json)。

工作分支 batch/20261202-e4635f3d，规范登记 lab/coordination 的 registry/20261202-e4635f3d/。恢复时沿用身份与事件，先取两分支最新头，读取项目的 charter.json、README、迭代及独立评审。独立工作目录的源码与证据可以从工作分支检出。阶段表只列实际已核实的节点，作者与评审分别写入自己的文件。完整交付以报告和正常交付分支实际内容为准。

| 项目 | 作者任务 | V1 代码版本 | 复现入口 |
|---|---|---|---|
| P01 | /root/p01 | 2e675add7bd5 | python check.py example |
| P02 | /root/p02 | 5552713b2b21 | python experiment.py check |
| P03 | /root/p03 | 74e37adebc7d | python verify.py evidence/study |
| P04 | /root/p04 | 5552713b2b21 | python verify.py |
| P05 | /root/p05 | 5e4c7e30a668 | python verify.py |

P01—P04 的第一轮独立评审按同一冻结基线 5552713b2b21 分配给 /root/literature、/root/method、/root/replicate，分别负责问题与文献、方法与实现、复现与反例。完成及修复状态以实际回执为准。P05 公共单张真实底片与受控三帧验证的证据边界分列在项目说明中。

P06 原咖啡烘焙声明在独立复核后释放。新声明为纸张试条，事件 1870，登记提交 8d1b0189808ff611d8c3513a3f074df1495be1c1，原事件与设计均可追溯。当前完整的六个备选保存在 candidates.json。P07 完整处理 CAMRAS 396680×256 观测；可离线复算制品随工作分支保存。P09 三幕短片已输出 36 秒、360 帧视频，并经桌面/窄屏回放、导出及真实盲审。P13 深图独立小步长积分检验已复现。

|追加检查点|源码版本|适用入口|
|---|---|---|
|P02 V2/V3 返修|c3df2184bbc1|python validate_analysis.py；长链数据与区间另见项目说明|
|P07 V1|d04d3d3899ac|python -B demo.py --out run-excerpt|
|P09 V1|7cc2be9dfa90|index.html；evidence/last-ferry.mp4|
|P13 V1|137e4cb96493|python -B verify.py|

科研 12 份初审已经完成并保存。继续时按 reviews 中的具体复现与验收条件逐项处理；V1 的研究结论及实用程序尚需完成各自闭环。
全部 16 个 V1 已分别冻结。共同可取的 V1 文件基线为 e6fdaa08ca9f（其中 P01、P02 已含后续修订，复原其 V1 使用上表）。P06、P08、P10、P11、P12、P14、P15、P16 各自的首次冻结分别为 8b38a50b3ea3、a70d5e5afd2c、ff3f70197618、9cb47fe31a11、e6fdaa08ca9f、e742ff94c5b1、4e23ca6368e7、5b35ce72acbd。普通项目依类型包含独立功能和视图评审，见 reviews。P01 实质修订与方法扩展的冻结版本为 45ea595c0c22；独立终验仍以逐项回执为准。
