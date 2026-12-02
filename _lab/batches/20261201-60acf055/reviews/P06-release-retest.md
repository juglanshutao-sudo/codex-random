# P06 最终独立复验

工作流初审由 /root/p05 执行，井水补偿实现和修正由 /root/p06 完成。批次主智能体 /root 未参与该项目计算、测试或制品的实现，作为第二名复验者从 V3 提交 `da6ee1b72ed6104131f90850a8c0bd1bf82f15e5` 的独立检出重放了原缺陷。

运行[初审的边界探针](probes/workflow-P06/zero.py)，第一个参数是冻结源码目录，第二个参数是待创建的输出目录。实测 102.413 kPa 对 1024.130 hPa 得到 exact 0 Pa 和 interpolated 0 Pa，两行均无负水柱标志。102.412 kPa 的负对照得到 interpolated −1 Pa、−0.0001019716212977928242570092743 m，负水柱标志正确。P06-W1 在原始触发条件和插值条件下已关闭。

从项目目录执行 `python -B -m unittest discover -s tests -q`，14 项通过。分别用 `python -B wellhead.py examples/site.json --verify evidence/demo` 及 `python -B wellhead.py examples/usu/site.json --verify evidence/usu` 重开两个保存包，每包通过三个来源哈希和四个输出文件比较。在临时副本的 coverage.csv 末尾追加字节后，复验退出码 2 并明确点名 coverage.csv。逐行检查还确认 3600 秒气压空窗内有两条水压记录，一个无水压落入的空窗仍报告气压端点异常。

接受 V3 的单位换算、气压配对、空窗报告及交接文件复算。现场传感器校准、仪器时钟与场地代表性未在本次试验中测量。
