# P04 下一抽的未知量独立复现

独立评审丙（/root/research_reproduce），2026-12-01 UTC，未参与项目实现。被审提交为 `24d3793c3affd901839f9562e5f8dbc12ca9acc5`。只读工作树为 `/workspace/lab-review2`，产物位于 `/tmp/a77-reprod-p04`。Linux x86_64、CPython 3.12.14、Matplotlib 3.10.8，绘图后端 Agg。

## 原实验与核对

```sh
cd /workspace/lab-review2/projects/*--p04
d=/tmp/a77-reprod-p04
mkdir -p "$d/mpl"
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$d/mpl" MPLBACKEND=Agg
python -m unittest -v
python evidence/unseen-v0.py > "$d/unseen-v0.txt"
python unseen_mass.py run --out "$d"
python sensitivity.py --out "$d/sensitivity.csv"
python plot.py "$d/conditions.csv" "$d/errors.png"
python unseen_mass.py sample > "$d/example.txt"
for f in trials.csv conditions.csv decisions.csv sensitivity.csv errors.png example.txt unseen-v0.txt; do cmp "evidence/$f" "$d/$f" || exit 1; done
```

8 个测试通过。固定种子 32401，4 种分布、2 种行预算、2 种块长、每个条件 512 次重复，共 8,192 个试次和 64 行估计量汇总，40/40 项预设诊断成立。四份 CSV 包含 8,192、64、40、40 行。上述 7 个产物与提交逐字节一致。从 trials.csv 的整数分子、分母重新计算每次真值及四个估计量，按条件重算偏差、偏差的 Monte Carlo 标准误、MAE、RMSE，64 行各项绝对差均小于 10⁻¹⁴。上述 8 个 block=4 条件中的朴素估计恒为零，已知块边界修正均降低平均绝对误差。

## 反例与问题

取两个类别，整数权重 (99,1)，每个训练序列仅含一个独立块，重复四次。用完整精确分布枚举两个可能的训练样本，无需随机误差。以下命令直接调用项目估计入口。

```sh
python -B - <<'PY'
from fractions import Fraction as F
from unseen_mass import observe, estimates
weights = (99, 1)
mae = [F(), F()]
for label, weight in enumerate(weights):
    row = dict(n=4, block=4, **observe(weights, [label], 4, [0, 1]))
    truth = F(row["unseen_weight"], row["total_weight"])
    result = estimates(row)
    for i, method in enumerate(("good_turing", "block_gt")):
        mae[i] += F(weight, 100) * abs(F(result[method]) - truth)
assert mae == [F(99, 5000), F(4901, 5000)]
print(mae)
PY
```

在该预算下修正值恒为 1，朴素值恒为 0，外部独立抽取的实际未见概率为 0.01 或 0.99。朴素 MAE 为 0.0198，已知块边界修正 MAE 为 0.9802。主表 H2 的胜出范围限于指定的条件。已知块边界本身不能保证修正对每个分布及预算都更好。

在固定提交中运行 `git ls-files -- README.md`（本项目目录）无输出。预登记称三个参照的链接会保存在成品 README，当前提交没有此文件。数值实验可以从 CLI 完整复现，读者入口及承诺的资料链接尚需补齐。此条只评估上述提交。

## 修订验收 · 2026-12-01 UTC

独立评审丙从 Git 归档 `06de4de48a83f245d071c9edca400411a06b21b3` 导出本项目，在上文相同环境复验。项目根目录的 README.md 已补齐复现命令、数据、参考文献及单独立块反例，并把胜出范围限定为预登记的八个四行块条件。检查 README 的 8 个本地链接均找到目标文件，3 个外部文献链接分别指向 Good 论文 DOI、占据计数论文 arXiv 页面及马尔可夫未见质量论文 JMLR 页面。本次检查外链目标地址，外部服务的实时可达性未复测。

运行 `python -B -m unittest -q` 得 8/8 通过。按 README 运行 `python -B unseen_mass.py sample --family uniform --n 128 --block 4` 得独立抽样未见质量 225/256。重新执行前一节的两类精确枚举，朴素 MAE 为 99/5000，修正 MAE 为 4901/5000，与新文档逐项吻合。原复现报告指出的 README 缺件及反例披露问题均已解决。从该 SHA 到 `f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9` 本项目目录的 Git 差异为空。
