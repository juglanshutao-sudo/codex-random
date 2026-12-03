# 独立评审与修复

V1 独立评审者 practical_review 核对了 DTU PDF 页 60 发表的 12 点，另外计算了 Cenv、n、Q50、R²、全部 12 项残差和剔除影响，并验证 CLI 重新导出逐字节相同。盲审认为桌面和手机曲线、图例与参考压力可读；手机首屏需要滚动才能看到 R² 和最大残差。评审发现同一目录从两场缩成一场时，旧第二场残差 CSV 仍在。独立证据存于批次 reviews/P07 的 visual.md、product/check.py、product/output.txt。

V2 已复现并修正剩余残差文件问题。作者加入缩场、错误输入、输出冲突、失败回滚、中止重试及并发复算。V3 对 DTU 全场和高压子集增加读数舍入情景与参考压力外推敏感度复算，并提升手机拟合诊断的位置。作者实测记录见 evidence/v2-export.txt、evidence/v3-enumeration.txt 与 evidence/browser-v3.txt。V2/V3 原评审复验由批次负责人安排，本文件未将作者测试计为独立复验。
