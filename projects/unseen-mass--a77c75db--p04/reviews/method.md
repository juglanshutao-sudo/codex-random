# P04 下一抽的未知量｜独立方法评审乙

评审者为 `/root/research_method`，未参与本项目的选题、实现或作者测试。初审版本为 `24d3793c3affd901839f9562e5f8dbc12ca9acc5`，执行日期为 2026-12-01 UTC。以下复验代码由评审者编写。

**评审结论：方法通过，初审提交缺失的成品说明已复查补齐。** 逐次复原全部 8,192 条记录的训练样本和独立留出样本，六项整数统计全部相符，64 行的七项数值摘要与独立结果最大差 2.22×10⁻¹⁶。批次预案在早期提交 937eae9，其后主实验提交中的预登记副本具有完全相同的 SHA-256。2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd 已提供 README、操作入口和引用。

## 抽样单位、真值与公平性

研究目标是从同一已知总体额外独立抽样，命中训练集合未见类别的条件概率。四种已知分布、两档 n、两档块长构成 16 个条件，每个条件有 512 次重复。独立随机流的键包含分布、n、块长、重复号与 train/holdout；各方法针对同一训练集合。真值从所有未见类别的整数权重直接计算。块内精确复制四次使逐行单现比例恒为零。已知块边界的修复利用外部信息；留出估计额外使用 128 个独立观察。比较同一目标的误差时须同时说明这些资源差异。

评审脚本以独立生成的权重、NumPy 二分票据映射、显式复制行和直方图重算六项逐次统计，并独立汇总真值均值、解析期望、偏差、解析偏差、MC 标准误、MAE 与 RMSE。额外用条件二项方差 M(1−M)/128 校准留出法，16 条件的经验 MSE 与条件预测均值之比为 0.9103–1.0658。8 个块长为 4 的分布与 n 组合里，修复减朴素 MAE 的配对均值均为负，范围 −0.82115 至 −0.13417。40 项预设判据均通过。这些判据检查指定生成机制的数值表现；实际依赖数据的块边界可辨识性需要额外观察。

**发现及处理。** 初审提交项目内同时加入预登记与结果，且项目根缺 README。追查批次级记录后，确认 937eae9 是 24d3793 的祖先，早期预案与项目内副本逐字节一致，解决了预登记时序的疑问。修订 README 明示外部独立抽样、留出的成本、已知重复块边界，示例复跑得到真值 225/256，与说明一致。

## 命令与原始输出

以下命令在 Bash 中执行，各段退出码均为 0。输出记录包含作者套件和另行构造的验证。复验使用 Python 3.12.14，涉及数组时使用 NumPy 2.3.5，稠密算子使用 SciPy 1.17.0。

### 固定提交的完整复跑

```bash
set -eu
cd /workspace/lab-review2/projects/*--p04
review_tmp=$(mktemp -d /workspace/lab-ops/reviews/P04/.method.XXXXXX)
trap 'rm -rf -- "$review_tmp"' EXIT
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$review_tmp/mpl" OPENBLAS_NUM_THREADS=1
git rev-parse HEAD
python -VV
python -m unittest -v
python evidence/unseen-v0.py
python unseen_mass.py run --out "$review_tmp/replay"
python sensitivity.py --out "$review_tmp/replay/sensitivity.csv"
for f in trials.csv conditions.csv decisions.csv sensitivity.csv; do cmp -- "evidence/$f" "$review_tmp/replay/$f" && sha256sum "evidence/$f"; done
```

```text
24d3793c3affd901839f9562e5f8dbc12ca9acc5
Python 3.12.14 (main, Aug 25 2026, 14:00:49) [Clang 22.1.3 ]
test_binomial_holdout_and_gt_by_exact_enumeration (test_unseen_mass.ExactValidation.test_binomial_holdout_and_gt_by_exact_enumeration) ... ok
test_failed_hypothesis_reported (test_unseen_mass.ExactValidation.test_failed_hypothesis_reported) ... ok
test_independent_streams_and_fixed_target (test_unseen_mass.ExactValidation.test_independent_streams_and_fixed_target) ... ok
test_integer_sampler_boundary (test_unseen_mass.ExactValidation.test_integer_sampler_boundary) ... ok
test_oracle_with_duplicate_blocks_and_frozen_holdout (test_unseen_mass.ExactValidation.test_oracle_with_duplicate_blocks_and_frozen_holdout) ... ok
test_reject_partial_blocks (test_unseen_mass.ExactValidation.test_reject_partial_blocks) ... ok
test_uniform_closed_form (test_unseen_mass.ExactValidation.test_uniform_closed_form) ... ok
test_zero_mass_and_all_singletons (test_unseen_mass.ExactValidation.test_zero_mass_and_all_singletons) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.006s

OK
E[M]= 3/16 E[GT]= 3/8 iid bias= 3/16 repeated GT= 0
8192 trials, 64 condition-method rows; 40/40 preregistered checks passed
12d05540e7e1b6ca27e1f0ef891340d900a0f3303aead23f48fc7fd096b87e00  evidence/trials.csv
4e730f8cc9d9870ca7d58ca88093cc46625b6920837eb0b938c1f5459ecd84bf  evidence/conditions.csv
43ff1c7c2799905f3b26b7186d5ac3b1d5be645a40283728b4ebfde9eb1d7a97  evidence/decisions.csv
c41ff0b4e0c3a6c3bf6512ccaf4f691e344126cbeacf0d49692d94c4929bc4e9  evidence/sensitivity.csv
```

### 独立基线与反例

```bash
cd /workspace/lab-review2/projects/*--p04 && PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python /workspace/lab-ops/reviews/P04/method_check.py
```

```text
8192 integer-ticket trials; 16 conditions x 512; all six exported counts matched
64 x 7 numeric summaries, max abs discrepancy 2.22e-16
holdout MSE / mean(M*(1-M)/128) range 0.9103..1.0658
8 paired repaired-minus-naive MAE gaps at b=4, range -0.82115..-0.13417
README.md exists False
```

### 后续提交复查

```bash
set -eu
cd /workspace/lab-review2
revision=2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd
review_tmp=$(mktemp -d /workspace/lab-ops/reviews/P04/.revision.XXXXXX)
trap 'rm -rf -- "$review_tmp"' EXIT
git merge-base --is-ancestor 937eae9 24d3793 && echo '937eae9 is an ancestor of 24d3793'
git show 937eae9:_lab/batches/20261201-a77c75db/feasibility/P04/unseen-plan.md | sha256sum
git show 24d3793:projects/unseen-mass--a77c75db--p04/evidence/preregistration.md | sha256sum
git archive "$revision" projects/unseen-mass--a77c75db--p04 | tar -x -C "$review_tmp"
cd "$review_tmp"/projects/*--p04
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python /workspace/lab-ops/reviews/P04/method_check.py
PYTHONDONTWRITEBYTECODE=1 python unseen_mass.py sample --family uniform --n 128 --block 4
rg -o '额外 128 个独立留出样本|实际采样中，连续相同标签也可能来自两次独立观测|一次外部独立抽样落入未见集合的概率' README.md
```

```text
937eae9 is an ancestor of 24d3793
71666150bdcdd2d569dadb13cf6c7c9a7571f2f6d8d5b21a675c10b97ae5f695  -
71666150bdcdd2d569dadb13cf6c7c9a7571f2f6d8d5b21a675c10b97ae5f695  -
8192 integer-ticket trials; 16 conditions x 512; all six exported counts matched
64 x 7 numeric summaries, max abs discrepancy 2.22e-16
holdout MSE / mean(M*(1-M)/128) range 0.9103..1.0658
8 paired repaired-minus-naive MAE gaps at b=4, range -0.82115..-0.13417
README.md exists True
seed = 32401
family = uniform
n = 128
block = 4
replicate = 0
seen = 31
singleton_labels = 0
singleton_blocks = 30
holdout_n = 128
holdout_novel = 109
unseen_weight = 225
total_weight = 256
truth = 225/256
zero = 0.000000
good_turing = 0.000000
block_gt = 0.937500
holdout = 0.851562
额外 128 个独立留出样本
实际采样中，连续相同标签也可能来自两次独立观测
一次外部独立抽样落入未见集合的概率
```
