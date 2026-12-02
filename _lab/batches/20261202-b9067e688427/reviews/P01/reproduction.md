# P01 独立复现与反例审查

批次 20261202-b9067e688427，V1 冻结提交 `faabd524622a084894808943a13d246a1e8e0abc`。审查者为独立工作代理 `/root/review_reproduce`（第 3 席），未阅读其余评审结果。Python 3.12.14、Matplotlib 3.10.8。在 /tmp 内复制冻结项目后执行下列命令。只写复制件与本报告。

```sh
python3 pilot.py > replay-pilot.txt
python3 check_cli.py > replay-cli.txt
python3 experiment.py reproduced > replay-census.txt
python3 figure.py reproduced/histogram.csv reproduced/comparison.png
python3 rook.py examples/cycle.board examples/blocks.board --json > reproduced/family.json
for f in reproduced/*; do cmp "$f" "evidence/${f##*/}"; done
cmp replay-census.txt evidence/census-run.txt
cmp replay-pilot.txt evidence/pilot.txt
cmp replay-cli.txt evidence/cli.txt
```

所有 `cmp` 成功，包括带压缩头的原始数据和 PNG。图像重绘使用 /tmp 下的 `MPLCONFIGDIR`。原始表 SHA-256 为 `7b6db9012d3d27bfd1a5aeb8bba6e931ee17dcd00adff688155c2c9e4fe17545`。先导同一行与不同列的样例分别为 12 与 14；原实验重新得到 66,066 张小表、34 个密度组、75 张种子与重标号样本。

我使用本报告同目录的 [reproduction-check.py](reproduction-check.py) 作第二条核算路径。在项目根目录运行 `python3 /path/to/P01/reproduction-check.py`。脚本对完整排列的占格掩码赋 1，再在允许格子集上作子集和变换，一次求出全部允许表的合法排列数。逐行读取压缩记录核对禁止掩码、计数与唯一性。四阶八禁格的五个频数为 4,860、4,464、3,240、288、18；固定逐列逐行禁格数后，最早出现不同解数的阶数和禁格数是 (3,4)。

额外运行两类 CLI 边界。五阶前 3 人只能选前 2 班，另 2 人可选后 3 班，每行与每列都含允许格，输出 0。十八阶只禁两个独立对角格，输出 5,711,921,639,424,000，与 18!−2·17!+16! 全等。两条 CLI 内部算法在两次均一致。

**结论：通过复现。** 计数、极小性及列举到的范围有独立证据。较大阶在此只抽查，无须改动冻结版本的研究结论。
