# 研发记录

## V0 · 能否构造可逆却非常敏感的窗

直接按余类相加计算 32 点底座 Hann 窗的平方和。运行 `python probe.py` 重现 [初次探查](evidence/v0.txt)。H 从 16 增至 32，最小覆盖从 1.351 降到 0.000260。产生了明确可测的差异，当时尚未验证实际逆变换或噪声能量口径。

## V1 · 从系数到恢复误差

实现酉 FFT、循环重叠相加、固定总能量的配对复球面扰动、最坏方向、盲区见证与带全部试验记录的 CLI。命令为 `python frame_noise.py examples/registered.json --output result.json` 与 `python verify.py`。12 个配置中 11 个可逆；盲区条件的分析范数严格为 0。独立 DFT/伪逆复核 15 个小模型；实测最大合成相对差 2.66e−15。结果见 [验证记录](evidence/verification.txt)。当前实测覆盖完整频率和单一主扫窗长，对通道缺失等改变模型的情况尚无实验结论；待独立审查。
