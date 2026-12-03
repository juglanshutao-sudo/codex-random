# P01 方法终审

独立评审 /root/research_methods。冻结提交 `e632b078c27d29e362aa472b6973a2c3efa58421`。**通过**。两项初审意见均已关闭，弱波新增实验具有分别计算的解析与数值对照。

## 参照网格与局部传播

在冻结树重跑初审探针，原始 64 格单例采用 256、512、1024、2048 格 HLL 参照时，成对相对误差分别为 25.38%、29.84%、32.10%、33.22%。1024 格参照在 0.8 和 1.2 m 台阶上的全槽峰都取于 x=1.796875 m，阶面下游峰值分别为 0.0006362854 和 0 m²/s。入口说明现在同时给出参照分辨率、峰值位置和两个分区的结果。

## 湿台阶弱波

重新生成 180 行数值方法/区域比较，主 CSV 与冻结文件逐字节一致。0.8 m 台阶在 2048 格、0.55 s 时，HLL 与特征法的下游剖面误差分别为 30.21% 和 1.97%。我另选注册表外的 0.65 m 槛、0.47 s、2×10⁻⁵ m 扰动，用界面迟滞时间的透射流量作分单元数值积分。解析峰值为 2.0928693×10⁻⁵ m²/s，64 格逐格积分与程序解析值的最大差为 4.57×10⁻¹⁹ m²/s。此例从 128 到 1024 格，特征法误差由 20.16% 降至 3.12%，HLL 由 34.51% 降至 20.63%。0.1 s 时信号尚未抵达，模型保留绝对误差，正确留空相对误差。[独立计算](method-final-probe.py) · [实测记录](method-final-observations.txt)

目视核对 `evidence/v3/transmission.png` 的波形、单位、五档分辨率与方法曲线，0.8 m 台阶的右图与 CSV 相符。研究讨论限定弱波、两侧有水、首次碰壁之前以及有限网格范围。HLL 的连续网格极限和真实干岸传播仍为开放研究问题，当前结果没有推定这两项。

在冻结项目目录执行了以下命令，均成功。

```sh
python -B verify.py
python -B verify_wave.py
python -B reviews/method-probe-v1.py
python -B scatter.py matrix --out /tmp/method-v3-21/waves
cmp evidence/v3/wet-step.csv /tmp/method-v3-21/waves/wet-step.csv
PYTHONPATH=. python -B reviews/method-final-probe.py
```
