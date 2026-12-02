# P02 V3 · 最终独立复现评审

**通过。** 从冻结提交 `1a2ce00c1084bcb737114e9d6b3a7d58231e3df1` 的归档在空白临时目录重跑，复核产品入口、原反例和新增结果。运行环境为 Linux、CPython 3.12.14。使用绘图时为 Matplotlib 3.10.8，P04 使用 NumPy 2.3.5、SciPy 1.17.0 和单线程 OpenBLAS。复核未修改产品或 Git。复现虽覆盖原始数据和结论，其外推范围如下文。

## 命令

下列命令在包含仓库 /workspace/lab 的环境中执行。另附同目录 P02-replication-final-check.py；可将变量 review 换成它的所在目录。

```bash
set -eu
review=/workspace/scratch/reviews
tmp=$(mktemp -d)
git -C /workspace/lab archive 1a2ce00c1084bcb737114e9d6b3a7d58231e3df1 pattern-berth--a83f6b--p02 | tar -xf - -C "$tmp"
cd "$tmp/pattern-berth--a83f6b--p02"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$tmp/mpl" XDG_CACHE_HOME="$tmp/cache"
python -B -m unittest -v
python -B berth.py replay --input examples/four-items.json
python -B berth.py study --out ../run
python -B berth.py ablate --out ../v3
diff -qr evidence/v1 ../run
diff -qr evidence/v3 ../v3
mkdir -p ../figure/evidence/v1 ../figure/evidence/v3
cp plot_results.py ../figure/
cp ../run/summary.csv ../figure/evidence/v1/
cp ../v3/summary.csv ../figure/evidence/v3/
python -B ../figure/plot_results.py
cmp evidence/comparison.png ../figure/evidence/comparison.png
PYTHONPATH=. python -B docs/reviews/P02-replication-check.py
python -B "$review/P02-replication-final-check.py"
```

## 复现结果和范围

10 项测试通过，包括四个不遵循指定分配规则的账本突变。V1 全部 256 对场景和 V3 相同种子的 256 对控制场景与其报告逐字节相等。根据重跑的两份汇总重绘研究图，SHA-256 为 cc26b6a9cf34104ec6ac2a759b0bddc77cc5599d2ddf1695ce71fdfb573707d3，与发布图相等。

重新运行独立逐箱扫描，16,380 个历史和流组合覆盖 163,848 个前缀；128 枚随机/小件先到配对的计数与离线最优均一致。大件历史后全来小件时，预留用 12 箱，Best Fit 与最优均为 6。把后六个改成大件，预留为 6 箱，Best Fit 为 9。

由每行大小件数量、64 件历史中大件计数独立计算预留额、固定策略、最优成本和差值。256 行、8 组 95% 配对引导区间均匹配。大件率 1/2、小件先到时，历史规则每百件节省 22.7112 箱，固定率 1 则省 23.1201 箱，历史的增量 −0.4089 箱，区间 [−1.0254,+0.1160]。大件率 1/8 时相对固定策略 +2.2034 箱，区间 [+1.0925,+3.4305]。

只有两种货型、一个历史窗口和指定固定率对照，结果没有衡量真实物流预测能力。
