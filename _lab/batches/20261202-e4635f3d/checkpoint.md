# 本批接续入口

工作分支 batch/20261202-e4635f3d，规范登记 lab/coordination 的 registry/20261202-e4635f3d/。恢复时沿用身份与事件，先取两分支最新头，读取项目的 charter.json、README、迭代及独立评审。独立工作目录的源码与证据可以从工作分支检出。阶段表只列实际已核实的节点，作者与评审分别写入自己的文件。完整交付以报告和正常交付分支实际内容为准。

| 项目 | 作者任务 | V1 代码版本 | 复现入口 |
|---|---|---|---|
| P01 | /root/p01 | 2e675add7bd5 | python check.py example |
| P02 | /root/p02 | 5552713b2b21 | python experiment.py check |
| P03 | /root/p03 | 74e37adebc7d | python verify.py evidence/study |
| P04 | /root/p04 | 5552713b2b21 | python verify.py |
| P05 | /root/p05 | 5e4c7e30a668 | python verify.py |

P01—P04 的第一轮独立评审按同一冻结基线 5552713b2b21 分配给 /root/literature、/root/method、/root/replicate，分别负责问题与文献、方法与实现、复现与反例。完成及修复状态以实际回执为准。P05 公共单张真实底片与受控三帧验证的证据边界分列在项目说明中。
