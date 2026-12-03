# P03 冻结版复现与反例 · 评审 C

**结论：81 个场景的合成实验及其事先限定的两条结果均复现。** 使用 `git archive 5416e984c5db6a923cf1ca4b7ae980b20ba620a2:fringe-detune--4e21931763--p03` 解入独立新临时目录。Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8，线性代数运算设置 `OPENBLAS_NUM_THREADS=1`。作者源码未改。

1. 在冻结目录运行 `python v0.py`、README 的 102° 零噪案例、`python experiment.py sweep --out rerun/sweep`、两次 `python figures.py` 和 `python verify.py`。405 行 sweep.csv、findings.json 及重画的两张 PNG 与冻结对象逐字节一致。验证器重建了全部四帧数据，三种代表情形通过直接矩阵检查，掩膜和圆周误差重开通过。
2. 预定有利条件的十对曝光全部改善，最小 0.26239582 rad。窄相位场与二次谐波的五个互异反例复现。标志案例得到错误相步 116.8264°，残差 0.00334014，拟合相位 RMSE 0.26569193 rad。
3. 新增案例探查均值范围：在标志案例上仅将相位中心由 −135° 改为 +45°，保持真步长 102°、跨度 0.12 rad、谐波比 0.14、零噪声。对导出的原始四帧以直接矩阵伪逆遍历 1,201 个相步，再独立计算同掩膜 341 个像素的圆周误差。最小落在 60° 端点，残差仅 0.00561141，固定法 RMSE 为 0.23630395，拟合法为 0.92297532 rad。相较固定法损失 0.68667137 rad。冻结 CLI 的四个量均通过独立核对。改变初相位中心会使窄场弱收益反向；广跨度、纯基频的有限比较仍获支持。

从冻结目录运行 `OPENBLAS_NUM_THREADS=1 python /绝对路径/reviews/P03/repro/counterexample.py`。见 [直接网格反演](repro/counterexample.py) 和 [输出](repro/counterexample.txt)。
