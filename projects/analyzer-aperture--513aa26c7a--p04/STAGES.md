# 实验阶段

## V0 · 四角能否恢复线性分量

目标是用独立于线性代数库的四角差分校验基本测量公式。`python3 -B evidence/v0_four_angles.py` 在 S0=10、S1=3、S2=−4 下给出四次强度和恢复值，最大绝对误差 4.45×10⁻¹⁶。原始 JSON 的 SHA-256 为 `1f79554a61776b1af696fb4de7345abc5d97b5d08048def77d55dcf0880363dd`。此阶段尚未对任意角、读出噪声和方向提示作检验。

## V1 · 同一份噪声下比较两套曝光

新增 SVD 反演、解析协方差、秩与低信号提示、轴向角度误差、配对蒙特卡洛与标准误，开放实验参数、原始噪声与四次读数导出。可执行 `python3 -B analyzer.py study 新目录` 再用 `fit` 重开两份 CSV。默认实验在四个方位上分别观测到 2164–2368 强度平方的配对平均损失差，详见 [报告](evidence/v1_example/report.json)。`python3 -B -m unittest -v` 运行六项试验，记录在 [v1_tests.txt](evidence/v1_tests.txt)。文件校验见 [v1.sha256](evidence/v1.sha256)。待独立审查，尚未使用真实设备。
