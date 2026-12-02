# Singularity Route · 奇异位形走线

一套可重复的平面三转动关节机械臂运动学实验。输入杆长、关节区间、初始姿态和笛卡尔路径，观察接近伸直时跟踪精度与关节速度突变的关系。控制位置 x、y；第三个自由度不承担次级任务。

![留出轨迹的误差和速度变化率](evidence/study/pareto.png)

## 运行

从项目目录运行，需要 Python 3.10+、NumPy、Matplotlib。MP4 另需可编码 H.264 的 FFmpeg。每个命令将覆盖指定输出目录中同名的结果文件。

```sh
python -m pip install -r requirements.txt
python -m singularity_route track examples/arm.json examples/path.csv --method adaptive-dls --out output
python -m singularity_route track examples/arm.json examples/path.csv --out video-output --mp4
python -m singularity_route study --out study-output
python -m unittest discover -s tests -v
```

[示例回放](evidence/demo/replay.mp4) · [可动画的 SVG](evidence/demo/replay.svg) · [逐步记录](evidence/demo/trace.csv)

arm.json 的 lengths 是三段杆长（m），q0/lower/upper 是三关节相对角度及区间（rad），speed 是三轴速度上限（rad/s），dt 是均匀步长（s）。CSV 第一行严格为 x,y，每行一对目标坐标（m），含初始参考点。没有时间戳；N 个目标生成 N−1 个控制区间。示例包含超出 1 m 最大半径的段落。

方法可选 pinv、fixed-dls、adaptive-dls；--amplitude 设置固定阻尼或自适应振幅，--threshold 设置最小奇异值的激活阈值。命令行演示默认 0.075 和 0.14，与冻结实验选出的 0.025 和 0.05 分开。复用实验参数请显式传参。奇异值与阻尼单位均为 m/rad。

## 读数

trace.csv 每行 t、q1–3、末端 x/y、target_x/y 为区间终点；sigma_min/max 和 damping 取步初。cmd1–3 是未裁剪命令，vel1–3 是执行速度，acc1–3 是相邻执行速度差除以 dt（初速度为零）。saturated 连续为 1 的行构成饱和时段。error_m 是终点跟踪误差。linear_residual_mps 比较执行速度的一阶预测与请求速度；actual_residual_mps 使用实际末端位移除以 dt；integration_residual_m 单独比较位移与 Jacobian 线性预测。metrics.json 汇总误差 RMS、各轴绝对加速度峰值、饱和比例及执行/参考弧长比；恒定目标的弧长比为 null。

## 留出实验

[冻结协议、文献和实验假设](docs/design.md) · [逐条件结果](evidence/study/holdout.csv) · [校准原始数据](evidence/study/calibration.csv)

固定与自适应各用六组参数和相同六条校准条件，之后在 16 条留出条件上比较三个方法。同一条件共用时间、初态、速度界及观测噪声。曲线图展示各条件等权平均，三个分图的坐标尺度不同。两轴越小越好。近奇异组速度变化峰值仅降低约 0.96%（16.35 降至 16.19 rad/s²），RMS 误差升高约 34.3%（0.197 至 0.265 mm），未满足 H1。远离边界时自适应与伪逆在本组获得相同误差（0.0787 mm），满足 H2。超界组的自适应误差较低，但轨迹长度比降至 0.956。相同速度上限并不保证相同执行速度。运动学轨迹没有碰撞、动力学、控制延迟或实物验证。

实际验证与局限见 [负责人报告](docs/owner-report.md)。
