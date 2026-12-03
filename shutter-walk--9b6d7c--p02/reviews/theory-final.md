# P02 问题与文献独立终验

评审者 `/root/review_theory`，2026-12-03。冻结提交 `e761d4ac22549651ac87c1efd7030c8474753537`，项目树 `8b42c210470b4d40379246308d098352a28c9769`。在 Linux x86_64 / Python 3.12.14 下，按 git ls-tree 和 blob 核验导出到独立目录 /tmp/theory-final-9b6d7c；以下命令从其项目子目录执行。

**终验通过。** V1 的满曝光样本只有抵消点的负侧。V3 另列七个条件，含左右两侧、中心及解析交点附近；README 标示为评审后补测。两个右侧种子 850123、811223 沿用初评探针，重跑对应同一份轨迹样本。对增加的条件应按补充实验解读。一维位移高斯似然的 Fisher 信息要求已知时序、固定短轨长度；联估 σ² 时还需内点条件。原论文附录 B 给出 Fisher 方法，采用不同参数化时需要按其导数转换。本项目用 D 和 σ² 直接求导，正确单列已知与未知 σ 两个问题。[Michalet 与 Berglund，附录 B](https://pmc.ncbi.nlm.nih.gov/articles/PMC4917385/) · [Vestergaard 等](https://backend.orbit.dtu.dk/ws/files/90238574/PhysRevE.89.022726.pdf)

`python -B -m unittest -q` 通过 12 项。分别对 examples/study.csv、examples/full-exposure.csv 执行 `python -B shutter_walk.py study --plan PLAN --out NEW`，原 12 条和补充 7 条均运行完成。重开补测的 summary.csv、precision.csv，与冻结文件 cmp 一致。满曝光 σ=1 的 9 帧近似区间 [−0.3373,0.06648] 跨零，65 帧为 [0.3413,0.3976]。接近反转点的实际区间 [0.003036,0.02632] 错过真实负差，README 已保留这次方向误判。单个区间落空不能测量区间程序的覆盖率。

另以独立标量累加 Fᵢⱼ=Σ(∂ᵢ log λ)(∂ⱼ log λ)/2，并直接求二维矩阵逆。D=Δt=τ=σ=1，9 帧时已知与联估标准差下界为 0.91842330、1.08943330，65 帧为 0.31389021、0.35922803，与新表相合。CVE 相对联估下界的约 8.6% 是标准差比值。D=0、σ=0 的空栏和局部无偏限制已明确。
