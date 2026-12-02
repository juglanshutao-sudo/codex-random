# 两个相邻的响应时滞能分开吗？

运行随附的实测例子，查看特拉华河两站流量在相同日期和错开一天时的互相关。需要 Python 3.12 和下方三个依赖。输出目录须为新目录。

```sh
python -m pip install -r requirements.txt
python echo_lags.py inspect --csv examples/delaware.csv --max-lag 8 --out my-river
```

打开 `my-river/observed.png` 看流量与逐格互相关，`ccf.csv` 保留完整数字。91 个日均值中，上游与下游同日相关为 0.997。把上游估计的 AR(1) 系数 0.854 用于两站后，第 1 天的相关从 0.853 降到 0.260，第 0 天仍为 0.982。本季度缺乏真实传播延迟标签，这些数值描述观测关联。日期、单位、流量质量标记和原始来源见 [样本说明](docs/sources.md)。

## 可控实验

```sh
python echo_lags.py study --out my-study
python echo_lags.py study --config examples/condition.json --out my-condition
python -B verify.py
```

时间序列分析者从一个持续输入和一个延迟响应中找两个作用时刻。以输入领先输出为正方向。橙线用原始数据，紫线用已知输入系数对两列同滤波，绿线用只从输入拟合的系数对两列同滤波。在主条件中，真实延迟为 4 和 6；未经滤波时，中间的第 5 格在绝大多数试验中挤掉了第 6 格。

![分条件恢复率和单次滞后谱](results/study/study.png)

| 配对条件 | 原始命中 / 240 | 已知系数 / 240 | 拟合系数 / 240 | 拟合相对原始，差值的 95% 区间 |
|---|---:|---:|---:|---:|
| 持续输入，N=384 | 3 | 240 | 240 | +94.2 到 +99.8 个百分点 |
| 白噪声输入 | 240 | 240 | 240 | −1.8 到 +1.8 |
| 短序列及强噪声 | 38 | 15 | 17 | −16.1 到 −1.0 |
| 第二脉冲反号 | 0 | 240 | 240 | +96.4 到 +100.0 |
| 两个延迟紧邻（4、5） | 240 | 240 | 240 | −1.8 到 +1.8 |

每个方法按互相关绝对值最大的两格计分。短序列及强噪声条件下，拟合方法恰好排对的 17 次里，两格均超过全窗口阈值的次数为 **0**。主条件中两格均超阈值的次数为 240。已知系数这里仅用于模拟对照。实际应用里，输出噪声经同滤波后方差变为原来的 1+ρ² 倍，滤掉持续性也会损失识别能力。完整条件、可证伪预测、区间构造、独立校准及范围见 [实验协议](docs/protocol.md)。

## 换自己的序列或条件

`inspect` 接受 UTF-8 CSV，`x` 为输入，`y` 为响应，每行一个样点。可增加 ISO 格式 `date` 列，程序会检查日期严格递增且间隔一致。无日期时保证次序和等间隔是数据提供者的责任。两列均需有限，常量窗口的相关无定义。所有方法及延迟使用同一批 N−L−1 个响应时刻。对于自己的文件，修改首个命令的 CSV 路径及窗口长度即可。程序保存输入文件 SHA-256、拟合系数、逐格曲线和公共样本数。

复制 [条件文件](examples/condition.json) 调整试验。可设置样本量 `n`、持续系数 `rho`、两延迟 `lag1/lag2`、脉冲强度 `b1/b2`、输出噪声标准差 `noise`、搜索窗口 `max_lag`、`seed` 和各分区重复数。允许零噪声、反向脉冲、负持续系数和零时滞。缺省字段取主条件值。输入过程方差固定为 1。每个条件配有独立校准分区和空响应审计分区。条件数值和拟合公式见 [研究方法](docs/method.md)。

| 输出 | 可复核的内容 |
|---|---|
| [config.json](results/study/config.json) | 将此文件传回 `--config`，重建全部条件 |
| [trials.csv](results/study/trials.csv) | 每个方法每次抽样的两格位置、有符号 CCF、是否命中及过阈值情况 |
| [summary.json](results/study/summary.json) | 15 组恢复率、全窗口阈值、留出空模型假阳性率、区间及配对计数 |
| [profiles.csv](results/study/profiles.csv) | 各条件第一条信号记录的每格 CCF，原始和已知系数方法另附总体解析值 |
| [river](results/river) | 观测数据曲线、数据指纹、CCF、拟合系数 |

Python 3.12.14（PSF License）、NumPy 2.3.5（BSD-3-Clause）、SciPy 1.17.0（BSD-3-Clause）、Matplotlib 3.10.8（Matplotlib License，基于 PSF）实测。项目附属依赖由 pip 解析。模拟序列、绘图和协议均为本项目原创。USGS 数据及三项方法参照的出处和能力差距见 [来源](docs/sources.md)。阶段结果见 [实验日志](docs/stages.md)。
