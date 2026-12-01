# P04 独立审阅 R1 · 残差核验和费用口径

审阅对象为 `51662bdf24381ff45941391a22750e950eb15d7b` 中的 PROTOCOL.md、README.md、experiment.py、evidence/runs.csv、evidence/report.json 及逐步轨迹说明。审阅者未参与设计或实现。注册明确规定早触发相对晚触发的效应、5 点门槛、500 个乘积和与求解器分开的终点评分。区间的解释限定在给定矩阵族及种子设计。

**独立检算。** 读取所有 1,024 行的 true_rel，依 `<= 1e-5` 重新分类，按网格、缩放和种子匹配。early10 与 late1 共同成功 139，均失败 97，仅 late1 成功 20，仅 early10 成功 0；相差 −7.8125 点。plain32、plain64 分别成功 108、160。对 16×16、spread 2、seed 0 重新取得四种求解器返回的 x，用标量循环访问每个点的四邻居，以 math.fsum 累加 b、中心项及邻接项，再计算二范数。plain32 在第 286 次乘积达到 1.0834291610150e−5，early10 第 300 次为 9.4353167908615e−6，late1 第 288 次为 9.7221256512757e−6，plain64 第 255 次为 8.0142960045206e−6。该复核确认记录的误报与晚复算恢复。

**文献核对。** 独立获取三个仓库的实际源文件并重算 blob SHA。SciPy `da9247aa` 的 406、422 行检查和更新递推残差；PETSc `a2f9a87c` 的 218–224 行重算残差及管线变量；Ginkgo `48cfc799` 的 139–140 行算残差范数。van der Vorst 与 Ye 已研究按可计算误差界选残差替换时刻，本实验只比较经典 CG 的一次复算与重启。[SciPy](https://api.github.com/repos/scipy/scipy/git/blobs/da9247aa12fdf812a3e9b4338278de5fc0f03f9d) · [PETSc](https://api.github.com/repos/petsc/petsc/git/blobs/a2f9a87c377a566ec5be82c3a2bd0e829eacd3d5) · [Ginkgo](https://api.github.com/repos/ginkgo-project/ginkgo/git/blobs/48cfc799715caf0207928dd6272256e1ea9a5ad6) · [van der Vorst 与 Ye](https://epubs.siam.org/doi/10.1137/S1064827599353865)

**R1-P04-1，轨迹证据范围，待复核。** 注册协议描述了运行、轨迹和每次乘积后的离线观测，没有写入 seed 0 子抽样。V1 按层每组只保留一个种子，共 32/1,024 条求解轨迹。终点完整。建议明确登记这是采样范围方面的补充或偏离，以及全轨迹适用的论断；也可补全日志。

**R1-P04-2，计时口径，待复核。** solve 在计 elapsed 后才执行必需的最终 stencil 评分，故该评分既不计入 solver_seconds，也不计入 diagnostic_seconds。后者只包含逐步观察；零右端归一约定也适用于终点评分。请把费用边界写清或增加终点时间列。两项问题不改变主终点、乘积预算和配对差。所测网格族量化误差和预算耗尽共同限制结果，数据无法直接推断实际硬件时间或其他矩阵族。
