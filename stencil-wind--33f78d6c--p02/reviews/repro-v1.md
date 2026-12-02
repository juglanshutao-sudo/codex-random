# P02 · Stencil Wind 独立复现与反例审查

审查者为独立复现代理 science_repro。待审代码为 V1 提交 `3565899872cb7901187c07f7810504dc7453df13`。用 `git archive` 将该提交导出到私有临时目录。环境为 Linux x86-64、CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8，BLAS 使用单线程。

## 实际复现

从导出的项目目录运行以下命令，输出路径均为新目录。主实验所生成的三个 CSV、汇总 JSON 与图像均逐字节一致。7 项单元测试通过。

```sh
OPENBLAS_NUM_THREADS=1 python -B wind.py benchmark --out ../fresh-p02
MPLCONFIGDIR=../mpl python -B figure.py ../fresh-p02
for f in cases.csv pairs.csv profiles.csv summary.json transport.png; do cmp "evidence/$f" "../fresh-p02/$f" || exit 1; done
python -B -m unittest discover -s tests -v
python -B wind.py run --shape hat --speed -1 --cells 127 --cfl 0.7 --phase 0.25 --time 0.413 --out ../example-p02
```

由 384 行原始轨迹独立配对，对照终点误差，得非单位 CFL 下余弦 72/72、矩形 72/72 的 L1 比值 ≤0.75，中位数分别为 0.04598665 与 0.43908287。原始轨迹最大的质量漂移 8.60423×10⁻¹⁶、范围越界 0、单步 TV 增量 8.88178×10⁻¹⁶。96 条单位 CFL 对照最大 L∞ 为 3.33067×10⁻¹⁶。上述值均符合冻结判据。cases.csv 的 SHA-256 为 `2c629b5211b1f89fb62dd098cea3e12d47d59e17333937212e5a857178f356d4`。文档中的负速度示例恰好用 75 步抵达终点，实际 CFL 为 0.69934667。

## 新反例 P02-R1

选择 CLI 允许的最小网格，把平滑余弦平移半个单元。主实验没有测试这种网格或终止时间。

```sh
python -B wind.py run --shape sine --speed 1 --cells 4 --cfl 0.5 --phase 0 --time 0.125 --out ../counter-p02
```

两种格式的 4 个终点单元值完全一致，L1 都为 0.05933172235264306，L∞ 都为 0.11866344470528611。质量、范围和 TV 三项漂移均为零。初始格点平均值在周期边界处形成成对平台，限制器无法在这一时间步提供有效的斜率修正。这是非单位 CFL 且误差为正的明确平局。主要实验的最低分辨率为 64。

**关闭目标**：记录上述命令和正误差平局，明示粗网格和单步设置可以令误差比等于 1。保留原先的条件覆盖和判据。
