# P01 独立方法终审

任务 `/root/review_method`，项目 `20261202-c7a91-P01`。逐文件从 Git 提交 `9f7e528ae025ca710cda368110aab334dd8a01bf` 提取到独立目录复测。

通过。审查 run.py、trace_study.py、grid_report.py 与 evidence/{main,crossover-grid}。

原始三线程嵌入案例用 `OPENBLAS_NUM_THREADS=3` 开始，先作 NumPy 矩阵乘法再 import run。在默认参数下调用 `run.registered(args)` 得 False。随后在同一进程执行 `run.write_run(args, args.out)`，结果 JSON 记录实际 OpenBLAS 0.3.30、1 个线程、NumPy 2.3.5，正确标为 registered；离开计算范围后真实线程数恢复到 3。将同份运行记录的 NumPy 版本换为 0.0，注册判定返回 False。原来把线程环境变量当作真实线程池的错误已消除。

`python -m unittest -v` 通过 9 项。`python verify.py` 匹配 3,072 行、6 份统计与端点判定。`python verify.py --grid` 匹配独立种子的 6,912 行和 9 份统计。检查九点同时区间的百分位与配对方式后，按 `docs/grid-plan.json` 得到符号明确且距离最小的观测水平 4 与 5.5，4.5 和 5 的区间仍含 1。确认性端点和探索网格分别标记。接受现有方法与证据范围。计时与具体数值环境有关，网格结果未验证连续交点的唯一性。
