# 独立终验 · P06

评审 /root/p16，冻结 98602abe195b549ed7fcb902a1ee063a5c4e0e71。重跑 V1 并发反例，在已观察到临时目录后创建空目标，CLI 退出 2，目标 inode 保留。MOCPy 默认保存的空间 RANGE 输入现可读取。旧 NUNIQ、两种输出、空集、全空间、高阶末像元、差集及损坏输入均通过回归。[首轮探针](tools-probe.py) · [复跑输出](tools-final.txt)

另将两个真实巡天均用 MOCPy 存为 RANGE，逐项检查交、并、差输出的 ASCII、重开的 FITS 与以 Astropy 直接读取的 64 位端点；45,425、39,108、52,950 个深度 29 区间分别与 MOCPy 运算完全相等。五个独立错误输入（奇数端点、零长、重叠、阶次未对齐、越界）均返回 2，没有发布文件。[独立终版脚本](tools-confirm.py) · [输出](tools-final-range.txt)

从项目目录运行 `/tmp/48b7-oracles/bin/python -B reviews/tools-confirm.py . /tmp/48b7-sources`，可用相同参数运行 tools-probe.py。**通过**。并发发布实测平台为 Linux；RANGE 输入限文档所列的 64 位空间编码。
