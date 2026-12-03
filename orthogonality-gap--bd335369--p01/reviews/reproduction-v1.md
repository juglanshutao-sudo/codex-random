# P01 独立审查 · 复现与反例

批次 `20261202-bd335369`。审查人 `/root/research_reproduce`，2026-12-03 UTC。冻结提交 `d48e44cf2d92abd3c45cb44c0be852e6b7fa931c`。环境为 Linux x86_64、CPython 3.12.14。

从仓库根目录执行以下命令，进入冻结快照的独立临时目录。

```sh
review_dir=$(mktemp -d)
git archive d48e44cf2d92abd3c45cb44c0be852e6b7fa931c:orthogonality-gap--bd335369--p01 | tar -x -C "$review_dir"
cd "$review_dir"
python -B risk.py
python -B experiment.py --out reproduced
python -B audit.py reproduced
python -B plot.py reproduced/measurements.csv reproduced/orthogonality.svg
python -B lapack_check.py
```

## 实跑结果

主扫描返回 780 行、49,400 个 Gram 上三角元素，12 组因子通过有理数复验。复生成的 9 个文件与冻结结果一致，gzip 文件比较了解压后的内容。按 CSV 中三项门槛重新查找，n=4、8、16 分别在 k=26、23、22 首次同时达标，最坏列对分别为 (2,3)、(7,8)、(13,14)。30 个 SciPy/LAPACK 样本重算 JSON 与原记录逐字节相同。使用 NumPy 2.3.5、SciPy 1.17.0。

用 Inkscape 1.4 将重绘 SVG 光栅化并打开。图例四种线型、双纵轴刻度与阈值线可读。左图 CGS 在 k=26 附近形成高平台，同段右图残差下降，与 CSV 走势相符。

## 新的独立参照与反例

用 mpmath 1.3.0 的 100 位运算，将程序返回的浮点列转置为 A、Q、R，逐元素求 `max(abs(x) for x in Q.T*Q-I)` 和 `norm(Q*R-A)/norm(A)`。SciPy SVD 对八列、μ=2⁻²⁶ 的独立条件数估计为 189812531.2485。

| 方法 | 最大正交缺陷 | 相对重构残差 | 投影点积 |
| --- | ---: | ---: | ---: |
| CGS | 0.4999999999999999 | 4.0002483e-25 | 28 |
| MGS | 1.0536712e-8 | 6.7927470e-25 | 28 |
| CGS2 | 2.2204460e-16 | 5.5511151e-17 | 56 |
| Householder | 3.6034900e-16 | 2.0770371e-16 | — |

再将输入替换为 `diag(1,1,1,1,1,1,1,2**-40)`，四法均给出正交缺陷 0、重构残差 0，独立 SVD 得条件数 1,099,511,627,776。这个高条件数反例说明列方向决定了实验现象的适用范围。

**关闭判据已满足。** 同一冻结输入同时满足三项预注册门槛，额外高精度复测得到相同量级，对角反例划定了从该矩阵族推广时的边界。复现与反例审查通过。
