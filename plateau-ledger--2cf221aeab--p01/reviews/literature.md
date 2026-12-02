# P01 独立审查 · 问题与已有工作

评审 /root/literature，2026-12-01。结论为**通过，H1 在预设范围内被反驳**。核对源码及合成 CSV 版本 `fe17cb69b5f8c3859f72285c0071f2b7e3f31cdd`，在私有目录逐文件 git show 后执行，Linux x86-64、Python 3.12.14。

**问题与参照。** 固定有序采样档后，档内重复数给出了加权平方损失。各法使用同样的插值方式，因此研究能区分训练点约束与档间外推曲线的适合程度。逐项读取 DESIGN 所列 Git blob，在 SciPy 中核实块起点和块权，在 scikit-learn 中核实去重与越界策略，在 R 中核实累积数据、拟合值和块端点。研究贡献是透明对照不同响应与噪声下的预测误差，现有参照已经实现核心估计器。[SciPy](https://github.com/scipy/scipy/blob/main/scipy/optimize/_isotonic.py) · [scikit-learn](https://github.com/scikit-learn/scikit-learn/blob/main/sklearn/isotonic.py) · [R](https://github.com/wch/r-source/blob/trunk/src/library/stats/R/isoreg.R)

**实测。** `sh verify.sh` 退出 0，重建 576 条试验记录。另将无序 CSV 六组读数 (3,2)、(1,4)、(4,6)、(1,2)、(0,1)、(2,0) 送入 `python ledger.py fit r.csv --at -5 1.5 8`，得到 [1,2,2,2,6] 与 SciPy 1.17.0 的按档计数加权解一致，越界标记为真、假、真。独立按 (curve,sigma,seed) 配对原始 clean_mse，低噪线性条件 PAVA 与两个基线各有 30/32 平局，配对中位数均为零，未满足八项全部严格为负的门槛。对两种噪声的局部回落，PAVA 相对档均值分别增加 0.00776805、0.00621439，两个工况均 32/32 变差。预声明反例没有混入 H1 判定。

验收依据为固定样本族、完整配对及独立测试观测，结论只适用于所列合成条件。未发现本职责内要求作者修改的问题。
