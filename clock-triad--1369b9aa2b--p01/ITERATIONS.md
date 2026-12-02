# 实验记录

- V0，先检验最难的辨识假设。运行 `python -B v0/check.py`，给三条正交分量增加相同的整数干扰。两世界逐点差分相等，三组样本方差各增加 32/7。保存运算、输入、输出于 v0/check.py、evidence/v0.json；可用 `sha256sum -c evidence/v0.sha256` 核验试验与预登记。
- V1，完成 4 个载荷情景 × 3 种记录长度 × 160 次配对模拟，保存全部 5,760 行时钟估计。保留负值并输出解析 MSE、模拟 MSE、偏差、区间与原始行。evidence/v1-tests.txt 为执行过的五组检查；evidence/v1.sha256 固定本阶段代码与输入。
