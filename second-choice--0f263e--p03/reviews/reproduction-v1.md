# P03 缺货后的第二选择 · 独立复验 C / V1

批次 `20261202-0f263ef70aef`。受审源码 `c7e6cf739a56a9d19db99e0690ee349e15b4fd8e`，项目树 `3a6343b1748bb99586ec6128dfd153b3747deec7`。Python 3.12.14，在冻结子树的新副本运行。

## 运行记录

```sh
repo=/workspace/lab-41
project=second-choice--0f263e--p03
scratch=$(mktemp -d)
git -C "$repo" archive "c7e6cf7:$project" | tar -xC "$scratch"
cd "$scratch"
python3 -B study.py fit examples/sales.csv > fitted.json
python3 -B study.py experiment --out run
python3 -B witness.py > witness.new
python3 -B verify.py
cmp fitted.json evidence/fit.json
cmp witness.new evidence/witness.json
for f in run/*; do cmp "$f" "evidence/${f#run/}" || exit; done
python3 -B "$repo/$project/reviews/reproduction/probe.py"
```

7 项自测通过。样例转购率为 0.948980 与 0.051724，选择 (0,8)，简单销量法选 (4,4)。拟合 JSON、精确证书及全部四份实验 CSV 逐字节重现。240 个训练/留出重复包含 1,152 个方法结果。A 常转 B 时，相比简单销量法每日期望节省的样本均值为 0.336883，配对区间 [0.284850, 0.399421]；B 常转 A 的相应数值为 0.161696 [0.104350, 0.224754]。

## 独立客流重放与替代成本

复验脚本从 design.json 的留出种子重新生成首选与接受替换意向。脚本对每个冻结订货配置从头逐单扣库存，分别计失销、余货和替代成交。全部 1,152 条配置的重算日成本与发布值最大绝对差为 2.13×10⁻¹⁴，每条替代笔数均等于总成交减首选成交。两个主判断在已注册成本函数下成立。

**成本假设敏感性，中等。** 在两种主要场景中，转购估计策略比简单销量法平均每天多交付 3.152833 与 0.970250 件替代品。给每件替代品赋相同额外代价，固定所选库存时，原来的平均成本优势分别在代价 0.106851 和 0.166654 时归零。取每件 0.25 个成本单位，原方案相对简单销量法变为每日多耗 0.451325 与 0.080867。建议紧邻原始总成本列给出两项盈亏平衡值，以便有替代服务代价的商家判断。该分析固定订货决策和接受意愿，未估计商家真实成本，亦未按新目标重新优化。
