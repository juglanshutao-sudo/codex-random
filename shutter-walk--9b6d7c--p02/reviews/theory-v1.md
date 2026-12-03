# P02 问题与文献独立评审 · V1

评审者 `/root/review_theory`，批次 20261202-9b6d7c，2026-12-02。冻结提交 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `d1a42ee2bbf17f88db667223d0c226528bd87453`。Linux x86_64，Python 3.12.14。按 git ls-tree 和 git hash-object 逐文件核对基线后，在 /tmp/theory-9b6d7c 下的独立副本运行。

## 判定与承诺

V0 预先定义矩形快门、已知零漂移、独立高斯定位误差、允许负估值以及成对 MSE 差，注明区间跨零时模拟未分辨。它们都能被独立轨迹或解析二阶矩否定。按 examples/study.csv 重跑，满曝光零噪声时 9 帧差 −0.4068，65 帧 +0.04474，两端近似区间均避开零。该统计量衡量特定估计式相对真值的风险。跨帧数的排名变化与恒定物理参数相容。

## 核对原文

Berglund 2010 讨论相机运动模糊、定位噪声及快门剖面。Vestergaard、Blainey、Flyvbjerg 2014 的式 (2)–(4) 分别给出位移方差、相邻协方差、较远协方差，附录 C 第 2 节展开协方差估计的方差。对本文矩形快门代入 R=τ/(6Δt)，得到 b=2DRΔt−σ² 和 a=2DΔt−2b。Michalet 与 Berglund 2012 在自由扩散下比较有限精度及 MLE、OLSF 等方法，论文的最优精度分析不能赋予项目的两估计式普遍排名。实验限制与文中相符。[Berglund](https://doi.org/10.1103/PhysRevE.82.011917) · [Vestergaard 等，位移矩及附录](https://backend.orbit.dtu.dk/ws/files/90238574/PhysRevE.89.022726.pdf) · [Michalet 与 Berglund](https://pmc.ncbi.nlm.nih.gov/articles/PMC4917385/)

## 预注册缺口及实测

`python -B -m unittest -q` 得 6 tests OK。`python -B shutter_walk.py study --plan examples/study.csv --out review-run` 实际产生 12 个条件，重开 crossings.csv 可读到 F=9 的根 −0.675502 和 0.812757、F=65 的根 −0.249206 和 0.251162。预注册提出“在 τ=dt 上检验两个方向”。按抵消点两侧理解这句话，冻结原表的两条满曝光记录均为 σ=0，即 r=−1/3；正 r 的记录使用 0.75 曝光。这影响“满曝光时两个方向都已取样”的判读，原表中短长轨反转仍可重现。

另作有标识的评审补测，运行 `python -B shutter_walk.py run --diffusion 1 --interval 1 --exposure 1 --sigma 1 --frames 65 --replicates 1024 --seed 811223 --out full-positive`。r=2/3，实测差 +0.36948，95% 区间 [0.3413,0.3976]，summary.csv 解析差 +0.386026。换 9 帧及种子 850123，实测 −0.13539，区间 [−0.3373,0.06648]，解析差 −0.204082。应将这类全曝光正侧结果注明为评审后补测，并对跨零的短轨组按事前规则判读。如“两个方向”指两种估计各能胜出，宜将原意写清，并把快门参数方向与风险差方向分别列出。
