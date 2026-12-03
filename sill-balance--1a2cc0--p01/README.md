# 岸槛上的静水

在 10 米长的闭壁水槽里，水面原本水平。把底部的台阶从 0.45 米升到 1.2 米，改变网格，再给上游一个 1 毫米的水面扰动。这个命令行实验同时输出初始状态、空白试验、受扰试验和两种格式的流量剖面，供水动力学学习者辨认计算产生的假波。

![静水伪流随网格变化，以及 1 毫米扰动后的流量剖面](evidence/comparison.png)

## 先看一次波形

在本目录运行。需要 Python 3.10+、NumPy；重画示意图还需 Matplotlib。开发环境为 Python 3.12、NumPy 2.3.5、Matplotlib 3.10.8。依赖可用时无须联网。

```sh
python -m pip install numpy matplotlib
python -B run.py case examples/sill.json --out /tmp/sill-example
python -B run.py matrix --out /tmp/sill-matrix
python -B verify.py
```

[示例](examples/sill.json) 的完整输入如下。

```json
{"bed":"step","height":0.8,"level":1.0,"amplitude":0.001,"cells":64,"time":0.55}
```

`bed` 可取 `flat`、`step`、`hill`。平底要求 `height=0`，台阶在离 x=5 m 最近的网格面上，奇数网格向上游取面，细参照沿用同一位置，光滑丘以 5.5 m 为中心、半宽 1.75 m。高度 0–3 m，水面高程 0.05–3 m，扰动幅度 0–1 m，单元数 8–1024，终点 0–2 s。沿湖面叠加以 3.5 m 为中心、半宽 0.85 m 的紧支撑余弦平方脉冲，初始流量为零。干处的初始水深取零。地形和水面在单元中心离散。

示例产生 [指标表](evidence/case/metrics.csv) 和 [九帧剖面](evidence/case/profiles.csv)。按 `method,t` 筛选，再按 `x` 绘制 `h+bed`、`q`、`blank_q`。水深 `h` 单位 m，流量 `q=hu` 是单位宽度流量，单位 m²/s。`newly_wet_m` 是初始深度不超过 1 微米、终态高于该阈值的单元总长度，`dry_cell_water` 是相同初始浅干区域终态水量（单位宽度，m²）。

示例的零扰动朴素流量背景 B 为 0.63525 m²/s，256 单元细网格参照中的扰动信号 S 为 0.001367 m²/s。静水重构的 B 为零，但其成对流量响应距参照仍有 25.4% 的相对无穷范数误差。把参照从 256 加密至 512、1024、2048 单元，这一误差依次变为 29.8%、32.1%、33.2%。

## 台阶下游是否收到这束波

全槽峰值可出现在上游。0.8 m 湿台阶和 1.2 m 露顶滩的全槽参照峰值均约为 0.001502 m²/s，位置均为 x=1.797 m。分别截取下游后，两例的峰值变为 0.0006363 和 0 m²/s。这里用 64 个观察单元、1024 个参照单元、1 mm 扰动与 0.55 s 终点。每次单例另存 zones.csv（带符号流量、峰值位置）和 geometry.csv（粗细静水体积与实际阶面）。9 格时，两种网格都在 4.44444 m 立阶，静水体积均为 5.55556 m²。自定义参照可加 `--ref-factor 16`。[参照分辨率](evidence/v2/reference-resolution.csv) · [分区结果](evidence/v2/signal-regions.csv) · [对齐验证](evidence/v2/step-alignment.csv)

在湿台阶、0.55 s 和 10⁻⁵ m 扰动上，直接匹配界面的线性特征法把 2048 格下游剖面相对误差从 HLL 静水重构的 30.21% 降至 1.97%。真值按湿台阶长波反射与透射关系解析积分；它同时区分上游的反向波和下游的正向波。可以改变槛高、网格、终点重算。[弱波实验、图与复跑入口](weak-wave.md)

## 哪些条件改变了结论

预先规定的五种底形、三种网格、七种幅值、两种格式共有 210 行。固定终点 0.55 s。下表给出无外加扰动时朴素格式的终态最大绝对流量，单位 m²/s。[完整原始表](evidence/matrix.csv)

|底形|32 单元|64 单元|128 单元|
|---|---:|---:|---:|
|平底|0|0|0|
|0.8 m 光滑丘|0.2848|0.1567|0.0786|
|0.45 m 台阶|0.3471|0.3641|0.3636|
|0.8 m 台阶|0.5728|0.6353|0.6271|
|1.2 m 露顶滩|0.9490|0.9786|0.9257|

- 光滑丘加密四倍后，点态伪流约降至 28%。0.8 m 硬阶在这个时间窗从 0.5728 升至 0.6271。三种硬阶上，最大的受测幅值 0.2 m 仍未越过朴素背景。此结论针对全槽峰值比较；其他位置、时刻或检测策略可能给出不同判定。64 格、0.8 m 台阶的后验反例把扰动增至 0.8 m，此时 S=1.1954 m²/s，超过 B=0.6353 m²/s。[幅值和零时刻反例](evidence/v2/detection-counterexample.csv)
- 在 64 单元、1.2 m 露顶滩的静水试验中，朴素格式使原干区有 2.8125 m 越过 1 微米阈值，总计 0.07551 m² 水量。重构格式对应两项均为零。表内全部重构空白试验的全程峰值不超过 1.03×10⁻¹⁵ m²/s。
- 两个主格式都在平底 Ritter 干床展开中随加密改善。32、64、128、256 单元的深度平均绝对误差依次为 0.02217、0.01731、0.01260、0.00851 m。所有矩阵行全程深度非负，最大水量偏移 3.56×10⁻¹⁵ m² 以内。[独立解析对照](evidence/ritter.csv)

## 数值约定与复验

中心格式和静水重构格式同用一阶有限体积 Euler 时间推进、CFL 0.4 和局部 Rusanov 通量。中心格式另加 −gh 乘以中心差分床坡。静水重构在各界面取较高床面，重建两侧非负水深并分侧补回静水压力差。闭壁使用相反水量动量的镜像状态。程序在负深或非有限数处停止，不截掉负单元来维持守恒。

将细网格 HLL 的受扰与空白的流量差保守平均到待测网格，取最大绝对值 S。背景 B 是待测方法空白试验终态的最大绝对流量。`above_floor` 采用 S > B + 10⁻¹² m²/s；`paired_error` 是待测成对响应与参照的最大绝对差。`relative_error` 在 S 高于数值门槛时给出。`blank_peak_q`、`min_h`、`mass_drift` 分别是空白全程最大绝对流量、受扰全程最小深度和受扰全程最大绝对水量偏移。

完整矩阵用 512 单元参照，推进至一个终点。单例默认用四倍细网格，强制步长落在八个等间距输出时刻，因而单例和矩阵结果会有轻微差异。HLL 与主方法共享一阶地形重构；其误差也会进入信号估计。Ritter 验证采用独立解析积分，验证时间在物理波到达两壁之前。模型限于一维、定宽、无摩擦浅水方程；粗网格大坡度上，流动水柱可能被界面最高床面截断。本实验也未对真实河道数据做校准。

```sh
python -B v0.py
python -B run.py matrix --out /tmp/sill-replay
python -B run.py case examples/sill.json --out /tmp/sill-replay/case
python -B plot.py --data /tmp/sill-replay
python -B verify.py
python -B sensitivity.py --out /tmp/sill-sensitivity
python -B scatter.py matrix --out /tmp/sill-waves
python -B plot_scatter.py --data /tmp/sill-waves
python -B verify_wave.py
```

[计算前方案](protocol.md) · [参照与文献差距](sources.md) · [自验记录](evidence/verify.txt) · [版本记录](versions.md)。本项目的计算输入、源程序、CSV 和图由批次原创产生，参考资料只以链接引用。NumPy、Matplotlib 的许可随各自发行包提供。
