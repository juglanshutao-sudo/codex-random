# 实验阶段

## V0 · 四角能否恢复线性分量

目标是用独立于线性代数库的四角差分校验基本测量公式。`python3 -B evidence/v0_four_angles.py` 在 S0=10、S1=3、S2=−4 下给出四次强度和恢复值，最大绝对误差 4.45×10⁻¹⁶。原始 JSON 的 SHA-256 为 `1f79554a61776b1af696fb4de7345abc5d97b5d08048def77d55dcf0880363dd`。此阶段尚未对任意角、读出噪声和方向提示作检验。

## V1 · 同一份噪声下比较两套曝光

新增 SVD 反演、解析协方差、秩与低信号提示、轴向角度误差、配对蒙特卡洛与标准误，开放实验参数、原始噪声与四次读数导出。可执行 `python3 -B analyzer.py study 新目录` 再用 `fit` 重开两份 CSV。默认实验在四个方位上分别观测到 2164–2368 强度平方的配对平均损失差，详见 [报告](evidence/v1_example/report.json)。`python3 -B -m unittest -v` 运行六项试验，记录在 [v1_tests.txt](evidence/v1_tests.txt)。文件校验见 [v1.sha256](evidence/v1.sha256)。待独立审查，尚未使用真实设备。

## V2 · 修复零度被排入 180° 箱的边界

方法审查给出的 0/60/90/150°、强度 70/40/30/60 产生负的微小 S2，原实现对极小负角取余得到恰好 180.0°。新增回归在旧实现上确实失败。统一的半开角度归一化仅将恰落在上端点的结果归回零。相同输入现为 0.0°，邻近的 179.99999° 仍正常。运行 `python3 -B reviews/method-probe.py` 对照[修复前](evidence/v2_before.txt)和[修复后](evidence/v2_after.txt)，两方案的分量误差无变化。运行 `python3 -B -m unittest -v`，[7 项通过](evidence/v2_tests.txt)。[V2 文件摘要](evidence/v2.sha256)属于此阶段快照。模型残差与椭圆方向精度留待下一阶段。
