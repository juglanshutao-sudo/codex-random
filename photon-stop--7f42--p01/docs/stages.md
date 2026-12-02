# 研发与复核记录

| 阶段 | 目标与实际变化 | 运行证据 | 尚待处理 |
| --- | --- | --- | --- |
| V0 | 实现周期卷积及显式伴随、RL 路径、计数拆分和独立探查。用非对称脉冲和均匀背景校验数值约定。 | `python -m unittest -v test_model` 五项通过；`python probe.py` 在预留窄线得到传感器 1 步、对象 10 步。输出在 `evidence/operator-tests.txt` 和 `evidence/probe.json`。 | 需要独立大量图像检验误差方向。 |
| V1 | 加入三族真值生成器、三光量及三核的配对实验、分离开发集、完整计数重拟合、真实 NPY 文件入口、逐候选导出、最差失效图。 | 主实验含 108 张开发图、288 张留出图、864 条留出拟合条件；`python photon.py restore evidence/example-counts.npy --sigma 1.8 --exposure 0.5 --seed 84 --out out/count-map` 处理 1,176 个光子，选择第 2 步。 | 等待三项独立审查；进一步检查边界处理和同一观测不同拆分的不稳定性。 |
