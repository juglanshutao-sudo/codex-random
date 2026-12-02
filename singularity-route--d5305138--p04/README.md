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

## V3 · 诊断伸直停滞，试探可下降的动作

下面的已知反例来自 V1 独立审查。臂从完全伸直的 [0,0,0] 开始，沿半径向内移动 50 mm 的目标在几何上可达。局部 Jacobian 没有瞬时径向速度，原来的三个控制器均保持静止。新模式在非零误差、基线关节位移极小时触发；从已有 SVD 构造零空间方向，在相同关节限位与速度界内试探，按真实末端位置的下降量选择可接受动作。observe 仅记录，poll 执行有限搜索。省略 --policy 可复现 V1。

```sh
python -m singularity_route escape-study --out escape-output
python -m singularity_route track escape-output/known/arm.json escape-output/known/path.csv --method adaptive-dls --amplitude .025 --threshold .05 --policy escape-output/poll.json --out escape-track --mp4
```

policy.json 保存 mode、step_rad（单一试探的最大角步长）、budget（整条轨迹可用的方向尝试数）。一步最多六次尝试，按固定方向次序消耗预算。events.jsonl 逐次列出触发时间、候选方向/实际角步长、基线及候选末端距离和最终行动。trace.csv 保留基线命令 cmd 与基线限幅后的 base_vel、最终执行 vel；saturated 仍表示基线命令发生裁剪。probe_fk 独立统计候选几何评估，comparison_fk 统计基线比较，rejected 为计算过但未被选中的候选数，skips 为未计算的方向。角步长试探可能产生较大的加速度；数值预算不赋予任何硬件安全保证。

![同一可达目标处的三种方法及其对照](evidence/escape/radial.png)

在这条 1 秒轨迹上，全部三个方法的终点误差从 50 mm 降至 0.418–0.429 mm。每个方法首次均比较了六个候选，接受一个，额外执行七次正运动学、零次 SVD。后续正常控制的误差一度超过 50 mm，峰值关节速度达到 2 rad/s、峰值加速度为 32 rad/s²，因此单步接受标准不能保证全程单调。外向超界与严格关节限位两个案例用尽预算，零次接受；普通圆轨迹零次触发。预算用尽只说明这次搜索结束。H2 的原远场结果发生在所有自适应阻尼均未激活时。

[冻结协议](docs/escape-protocol.md) · [30 条逐条件结果](evidence/escape/summary.csv) · [新策略 MP4](evidence/escape-cli/replay.mp4) · [候选事件日志](evidence/escape-cli/events.jsonl)
