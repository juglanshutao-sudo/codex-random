# P11 独立终验

评审 /root/proof_final，2026-12-02。用 `git archive 96cff2f52680e29b3d13c6e51a27ec041b6eeade universe-patch--f032a235--p11` 独立解包。Linux、Node v24.22.3、Python 3.12.14、Chromium 156.0.8078.79、PyMuPDF。

在归档内运行 `node tests/core.cjs`、`node tests/spike.cjs`、`node tests/repack.cjs`、`python3 tests/browser.py --out /tmp/universe-final`、`python3 reviews/handoff-check.py "$PWD" /tmp/universe-final`。原 400 个三宇宙项目返回 350 个完整计划和 50 个阻塞。复核地址 512 边界、固定重叠、跨宇宙原子性、撤销、错档保护与清单重开。下载的 JSON 重建 176 个不重叠地址，CSV 与一页 A4 的十个记录均匹配。

曾经复现的长度 90 位置字段，在 390 像素视口下，编辑前后页面宽均为 390，位置单元格右侧为 x=317，地址列完整显示。长工程名和灯号可换行。触控可精确跳转、定位另一宇宙待办并编辑固定碰撞条目。实测碎片重排在桌面、手机各完成一次。手机截图的 Recovered allocation 明确列出 P2 的 005–006 和 P3 的 001–003；两笔差异由 Apply 同时写入，Undo 恢复初态。

新增 `node reviews/packing-check.cjs .`。独立求解器保存所有合法的逐地址占用位图，以 600 组随机洞位和可变足迹核实可行性，结果为 72 组有解（其中 5 组须启用重排），528 组无解。每个返回项目逐地址验证固定项、碰撞和跨宇宙重用 512，原输入逐字节保持。另构造 12 个长度 19 的空区与总长 228 的偶数足迹；依据奇偶性至少损失 12 个通道。程序到达 20,000 节点时报告未知，保留输入。结论：通过离线地址规划范围的终验。本次使用浏览器和打印 PDF，未接入舞台控制器或实体灯具。
