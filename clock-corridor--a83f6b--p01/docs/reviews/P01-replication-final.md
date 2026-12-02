# P01 V3 · 最终独立复现评审

**通过。** 从冻结提交 `e4c9ef5b554f68e864c5495c625881614935427b` 的归档在空白临时目录重跑，复核产品入口、原反例和新增结果。运行环境为 Linux、CPython 3.12.14。使用绘图时为 Matplotlib 3.10.8，P04 使用 NumPy 2.3.5、SciPy 1.17.0 和单线程 OpenBLAS。复核未修改产品或 Git。复现虽覆盖原始数据和结论，其外推范围如下文。

## 命令

下列命令在包含仓库 /workspace/lab 的环境中执行。另附同目录 P01-replication-final-check.py；可将变量 review 换成它的所在目录。

```bash
set -eu
review=/workspace/scratch/reviews
tmp=$(mktemp -d)
git -C /workspace/lab archive e4c9ef5b554f68e864c5495c625881614935427b clock-corridor--a83f6b--p01 | tar -xf - -C "$tmp"
cd "$tmp/clock-corridor--a83f6b--p01"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$tmp/mpl" XDG_CACHE_HOME="$tmp/cache"
python -B -m unittest -v
python -B experiment.py run ../run
python -B witness.py > ../witness.json
cmp evidence/v0-witness.json ../witness.json
for f in trials.csv summary.csv decision.json; do cmp "evidence/$f" "../run/$f"; done
python -B experiment.py compare examples/narrower.csv --truth-us 0 > ../narrower.json
python -B experiment.py compare examples/repeated-route.csv --truth-us 7 > ../repeated-route.json
for f in narrower.json repeated-route.json; do cmp "evidence/$f" "../$f"; done
python -B benchmark.py ../run/trials.csv ../theory
for f in theory.csv clustered.csv; do cmp "evidence/$f" "../theory/$f"; done
PYTHONPATH=. python -B docs/reviews/P01-replication-check.py
python -B "$review/P01-replication-final-check.py"
```

## 复现结果和范围

11 项测试通过。逐字节复现 V0 见证、3,072 行主数据、36 行汇总、假设判定、V2 两份路径和 V3 两份新增数表。复跑旧评审脚本后，Q32 的三个 p95 仍是 310.5、649、3121.25 µs，主比值 0.4784283513，95% 区间 [0.3887343533, 0.5908385093]。原真值 +7 µs 的相关路径给出 [−23,7]，中点 −8 µs，最短往返 +7 µs。偏移跳变输入仍以状态 2 退出。

V3 另对离散指数随机变量直接求和，计算期望和方差。13 行理论值与直接求和得到的平均偏差、平均宽度及标准差之间最大绝对差 2.83×10⁻⁹ µs 以内。从种子和四对独立均匀分位重建 256 条成块路径，逐行一致。Q32 成块平均偏差 +823.4765625 µs，宽度 6630.1640625 µs。

结论只涉及固定偏移和所选模拟排队模型。时间相关性的影响基于八次一块的模型，不能从中估计真实链路的独立信息量。
