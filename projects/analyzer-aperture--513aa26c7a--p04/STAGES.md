# 实验阶段

## V0 · 四角能否恢复线性分量

目标是用独立于线性代数库的四角差分校验基本测量公式。`python3 -B evidence/v0_four_angles.py` 在 S0=10、S1=3、S2=−4 下给出四次强度和恢复值，最大绝对误差 4.45×10⁻¹⁶。原始 JSON 的 SHA-256 为 `1f79554a61776b1af696fb4de7345abc5d97b5d08048def77d55dcf0880363dd`。此阶段尚未对任意角、读出噪声和方向提示作检验。

## V1 · 同一份噪声下比较两套曝光

新增 SVD 反演、解析协方差、秩与低信号提示、轴向角度误差、配对蒙特卡洛与标准误，开放实验参数、原始噪声与四次读数导出。可执行 `python3 -B analyzer.py study 新目录` 再用 `fit` 重开两份 CSV。默认实验在四个方位上分别观测到 2164–2368 强度平方的配对平均损失差，详见 [报告](evidence/v1_example/report.json)。`python3 -B -m unittest -v` 运行六项试验，记录在 [v1_tests.txt](evidence/v1_tests.txt)。文件校验见 [v1.sha256](evidence/v1.sha256)。待独立审查，尚未使用真实设备。

## V2 · 修复零度被排入 180° 箱的边界

方法审查给出的 0/60/90/150°、强度 70/40/30/60 产生负的微小 S2，原实现对极小负角取余得到恰好 180.0°。新增回归在旧实现上确实失败。统一的半开角度归一化仅将恰落在上端点的结果归回零。相同输入现为 0.0°，邻近的 179.99999° 仍正常。运行 `python3 -B reviews/method-probe.py` 对照[修复前](evidence/v2_before.txt)和[修复后](evidence/v2_after.txt)，两方案的分量误差无变化。运行 `python3 -B -m unittest -v`，[7 项通过](evidence/v2_tests.txt)。[V2 文件摘要](evidence/v2.sha256)属于此阶段快照。模型残差与椭圆方向精度留待下一阶段。

## V3 · 对实测读数检查模型适配与方向精度

复现审查者构造了残差显著但方向门限仍会通过的读数。方法审查者展示了聚簇角下圆门限保守，文献审查者用零真值测得了通过门限的实际次数。针对三条发现，新增残差子空间的卡方适配检查、线偏振二维 95% 椭圆检验与切线投影方位区间。模拟统计新增两种门限的通过比例。σ=0、模型不相容及秩亏的输出单独定义。入口与解释见 README“如何判断一组实际读数”。

复查命令与阶段产物如下。

- `python3 -B reviews/method-probe.py`：零度输出 0.0，保守圆在短轴样例仍标记 low_signal。[方法探针输出](evidence/v3_method.txt)
- `python3 -B reviews/literature-probe.py .`：整体旋转 18° 的两种均匀设计配对平均损失差 5.50×10⁻¹⁶；双轴输入的秩为 2。[文献探针输出](evidence/v3_literature.txt)
- `python3 -B analyzer.py fit reviews/repro-misfit.csv --sigma 1`：原始四角的 40σ 正交残差带来 χ²=1600，自由度 1；仍可读到基于拟合分量的原先圆门限。[模型反例](evidence/v3_misfit.json)；复现报告另一组旋转方案得到配对差 1098.36±71.2、1005.70±66.9。[旋转复算](evidence/v3_repro_rotated.txt)
- `python3 -B evidence/v3_cases.py`：短轴样例 D²=16，角区间宽 84.216°。真零输入允许全部 180° 方位。12,000 次独立零信号复本证明假阳性会出现。[七例与零真值模拟](evidence/v3_cases.json)
- `python3 -B -m unittest -v`：[12 项通过](evidence/v3_tests.txt)。包括根据 20,001 个椭圆边界点交叉检查切线、整体旋转与跨零区间、σ=0、秩亏、从原始复本独立复算两种门限。[V3 文件摘要](evidence/v3.sha256)

范围仍为理想检偏器和已校准、独立同方差高斯读出噪声，实际仪器与其他噪声分布未经验证。此处记录作者复算，不代替独立复验。
