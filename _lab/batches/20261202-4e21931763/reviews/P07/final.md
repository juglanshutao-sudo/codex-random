# P07 · 原独立评审最终接受

评审者 /root/practical_review，2026-12-03 UTC。冻结提交 ccffb70af8e073c391d57d624577d349326cc68e。独立用 git archive 提取单项目子树。**接受 V3。**

先看两张新版手机截图。曲线下方的首屏显示对数域 R² 0.99783 与第 12 点 −3.10% 残差。另一图把净压 52 Pa 以上仅剩两点、50 Pa 属外推、拟合指数 0.4731 和各扰动范围同时列出。以冻结资产在 Chromium 390 px 视口复演，能导出载有选点 11、12 的情景 JSON。把下限改到 100 Pa 后导出禁用，恢复 0 Pa 即可再次出单。[截图摘要](final-evidence/screenshots.sha256) · [浏览器结果](final-evidence/browser.txt)

独立复现原阻断流程，同一目录由两场改发一场后，原 residuals-2.csv 已删除，另存的现场笔记保留。无效方向输入使上一代所有文件逐字节保持完整。另行跑过中途异常、进程中断、六个并发写入与重试，输出代完整。原问题关闭。[独立实跑](final-evidence/independent.txt) · [事务与原计算回归](final-evidence/transaction.txt)

另造正压、m³/h 单位的四点输入，保留三点，参考压力为 42 Pa。枚举 56 个基于原始显示单位舍入的直接回归，得 183.213303–183.648459 L/s，与新功能结果一致。三组 DTU 归档情景另经 102,400、20、832 次回归复验。这里的压力端点是逐点扰动枚举，图中也写明其边界，不能作为全误差置信区间引用。[独立脚本](final-evidence/check.py) · [DTU 回归](final-evidence/regression.txt)
