# P15 独立终验 · 通过

/root 检验 3c6decfd4970434fe5ce201d29412327c29990f6。先看终版界面，选中单元能直接导出其源坐标和累加轨迹。独立快照运行 python -B verify.py、python probe/browser.py；node trace.js examples/negative-wave.json --vcd 0 0 的输出与归档逐字节相同。共同 +2 和 −2 保留原时钟与乘积 31；只有 A 偏 +1 时得到 14，在真实界面修一通道恢复 31，撤回回到 14。另测保留多数 −2、保存修订并在 t−2 重新载入。原有 74,000 个 PE 事件、四项独立 VCD 解码、下载/CLI 比较、真零和无效令牌均通过。实现已能把概念实验带入波形查看流程，尚未与真实 RTL 或器件交叉测量。
