# P04 V4 · 最终独立复现评审

**通过。** 从冻结提交 `2b47754d4104ef5ed782dd3c922630695e1fb8ad` 的归档在空白临时目录重跑，复核产品入口、原反例和新增结果。运行环境为 Linux、CPython 3.12.14。使用绘图时为 Matplotlib 3.10.8，P04 使用 NumPy 2.3.5、SciPy 1.17.0 和单线程 OpenBLAS。复核未修改产品或 Git。复现虽覆盖原始数据和结论，其外推范围如下文。

## 命令

下列命令在包含仓库 /workspace/lab 的环境中执行。另附同目录 P04-replication-final-check.py；可将变量 review 换成它的所在目录。

```bash
set -eu
review=/workspace/scratch/reviews
tmp=$(mktemp -d)
git -C /workspace/lab archive 2b47754d4104ef5ed782dd3c922630695e1fb8ad spoke-fork--a83f6b--p04 | tar -xf - -C "$tmp"
cd "$tmp/spoke-fork--a83f6b--p04"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$tmp/mpl" XDG_CACHE_HOME="$tmp/cache"
python -B -m unittest -v
python -B example.py > ../example.txt
python -B study.py --out ../run
python -B calibration.py --source ../run --out ../v3
for f in decisions.json metrics.csv supports.csv mesh.csv truth.csv missing.csv spectra.csv.gz; do cmp "results/$f" "../run/$f"; done
for f in calibration-clean.csv calibration-summary.csv; do cmp "results/$f" "../v3/$f"; done
python -B -c "import json; assert json.load(open('results/v0.json')) == json.load(open('../example.txt'))"
mkdir -p ../figure/results
cp figure.py ../figure/
cp ../run/metrics.csv ../figure/results/
python -B ../figure/figure.py
cmp results/noise-errors.png ../figure/results/noise-errors.png
PYTHONPATH=. python -B docs/reviews/P04-replication-check.py
python -B "$review/P04-replication-final-check.py"
```

## 复现结果和范围

10 项测试通过。V0 数值逐项相等；V1 所有结果文件及新汇总重绘图与发布版逐字节相等，图的 SHA-256 为 1f8b1f212cfade219d708ae31060a921d0ea5f16d8bd59b78414c08ecd21fe00。此前的连续梁边界特征方程独立验证了 405 个有限元模态，三种支承中的最大相对差 2.64×10⁻⁶。H1 比值 0.15284221536587694，H2 四阶、二阶命中分别为 6764、4151，分母 6912。C14 共同提高频率 2% 仍给出张力 832.32 N，残差 6.47×10⁻¹⁷。

V3 重跑 729 组无噪拟合和 54 行汇总，累计 187,353 次参数拟合。两份校准输出逐字节复现。将跨度、线密度、时基倍率直接施加于原来的估计，重新统计了全部 54 个格子中两个相对误差超过 10% 且未报警的计数；全部匹配。

**V4 极小 EI 和可行域。** 在 CLI 以原始十进制字符串输入 L=.24，μ=.02，一阶 100 Hz，误差界为零。我从两项读数的精确有理数差求交点，同时核对导出的两项 T 端点与 π²EI 端点。二阶 200.00000003 Hz 得到 EI=+2.6892749621×10⁻¹¹ N·m² 的唯一非零解；199.99999997 Hz 得到负点估计和空非负可行域。二阶恰为 200 Hz 时 EI=0 可行。两路输入缩到 200±10⁻⁵⁰ Hz，仍区分 +8.96425×10⁻⁵⁴ 的唯一正解与镜像空域。

三模态的 ±1% 频带在 (99,200,303) 与 (101,200,297) Hz 上都允许 EI=0。把上端 303 增加 10⁻⁴¹ Hz 后仍有正刚度解且排除零，把下端 297 降低 10⁻⁴¹ Hz 后无非负解；颠倒阶次和读数的输入顺序，完整区间 JSON 相同。零误差不共线三元组 (100,200.00000003,300.0000002) Hz 也正确返回空域。附加脚本包含每个 CLI 调用；项目测试还将 160 组精确约束与独立顶点枚举比较。

这些极端末位用于区分数值分支，缺乏实物测量依据。频带结论依赖给定标定参数、简支梁和误差界；输出为两个参数各自可达的边际区间。
