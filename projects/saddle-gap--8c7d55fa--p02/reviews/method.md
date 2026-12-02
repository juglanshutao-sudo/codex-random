# 摆顶余角 · 方法评审通过

项目 20261201-8c7d55fa-P02，作者版本 1.0-review。评审任务 `/root/research_method`，角色为方法与实现评审。UTC 2026-12-02。审查提交 `651835e631111b36228ecdf9d647b9a7a0a34d45`。以 `git ls-tree -r` 取得该提交的路径和 Git blob ID，逐文件用 SHA-1 核对对象头及内容后复制到临时目录运行。系统为 Linux x86_64、glibc 2.41、CPython 3.12.14。 额外的高精度检查使用 mpmath 1.3.0。

## 配对设计与逐行检查

核读 `physics.py`、`saddle.py`、`diagnostics.py` 和 `reproduce.py`。三个坐标/起点组共享 RK4、步长和过底定位。每组把同一条轨迹送给两个计时规则。步长固定，达到事件所需步数可不同，CSV 保留每组成本。常规角采用 math.pi 构造初角，诊断程序由较高精度 π 恢复该初角所代表的释放余角，匹配组因此能分离输入量化和轨迹因素。事件插值构造带方向的 Hermite 三次式，用正确方向的夹根区间做二分。

读取 `evidence/sweep.csv`，核对 7×6×3×2 个唯一组合，126 条轨迹，123 条过底、3 条时窗截止。全部记录满足 `force_calls == 4*steps`，同一轨迹的两个计时行共享状态、步数、成本。对全部已过底行计算 `(input_bias + march_and_hermite_bias + event_bias) - (estimated_period - target_period)`，本机最大绝对残差为零；截尾行均留空估计值。

另执行 `python -B -` 逐行设置 `mp.mp.dps=105`，用 `4*mp.ellipk(mp.cos(mp.mpf(float(row["gap_rad"]))/2)**2)` 算每个余角的参照，AGM 输出与其最大相对差为 4.07×10⁻¹⁶ 以下。在主测点从已交付周期和此独立参照复算，angle、gap、gap_matched 相对误差依次为 0.0963711420621、1.87927781053×10⁻¹²、0.00096451155323；首动步号为 1409、1、1，力评估数为 38528、35140、35108。正文采用双精度 AGM 的末位差异符合参照精度。研究输入来自理想无阻尼单摆，无观测仪器或人群抽样。

## 命令及边界

```sh
python -B -m unittest -q
python -B reproduce.py audit-repro
python -B saddle.py case --gap 0.2 --step 0.03125 --horizon 0.02 --csv
```

单测 10 项通过。比较 `audit-repro` 与 `evidence` 内的同名文件，五张 CSV 和主结果 JSON 字节完全一致。独立短时窗例只容纳零个整步，六行均返回 horizon_reached，评估数为零，周期和误差留空。注册范围内主判据得到支持；两种坐标并非在所有初始角与步长都产生相同改进幅度。这里的预算比较采用相同步长、相同积分器，到达事件时记录实际工作量。[轨迹实现](../physics.py) · [原始记录](../evidence/sweep.csv)
