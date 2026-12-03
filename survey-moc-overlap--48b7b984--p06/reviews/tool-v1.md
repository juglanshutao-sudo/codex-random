# 独立工具审查 · P06

评审 /root/p16，从提交 4dcc4fd05c2e7ea2e22e694c7d19633504ea94a0 的冻结副本运行。以挑选共同分析天区的研究者身份，独立读取两张 GALEX/SDSS FITS，再用 MOCPy 比较交、并、差的全部深度 29 区间与 sky_fraction。两种导出均重开成功，交集覆盖 45,425 个区间。低阶展开、重复父子、四兄弟、全空间扣掉最后一个高阶单格、空域、损坏输入及面积恒等式也通过。[完整实验命令源码](tools-probe.py) · [输出](tools-results.txt)

**V2 应修复并发发布。** 在真实输入运算开始后、发布前由另一进程创建空目标目录。命令仍退出 0，旧目录的 inode 被替换，违背“不覆盖已存在目标”的约定。重跑时应返回非零，并保留该目录 inode，同时清理临时目录。

**V3 应补真实库默认的空间 RANGE 互操作。** 用 MOCPy 0.21.0 将同一 GALEX 足迹按默认 FITS 格式保存，头部 ORDERING=RANGE。V1 明确报告格式不支持（退出 2）。这是已声明的功能差距，对实际读入 MOCPy 生成的文件有直接影响。建议至少实现空间 RANGE 输入与安全范围校验；重读该文件与输入 NUNIQ 应产生完全相同的区间，时间或混合 MOC 仍需明确诊断。[IVOA 2.0 第 6 节及表 3](https://ivoa.net/documents/MOC/20220727/REC-moc-2.0-20220727.pdf)

重跑方式：在项目目录执行 `MPLCONFIGDIR=/tmp/p16-mpl /tmp/48b7-oracles/bin/python -B reviews/tools-probe.py . /tmp/48b7-sources`。V1 的几何计算通过；等待修复后独立复验。
