# P02 逗差归航 · 独立复验 C / V1

批次 `20261202-0f263ef70aef`。受审源码 `c7e6cf739a56a9d19db99e0690ee349e15b4fd8e`，项目树 `393a4b83a5adca0c1b816a437eb20817761b1ab0`。在冻结子树的临时副本运行。Python 3.12.14、SciPy 1.17.0、Matplotlib 3.10.8。

## 运行记录

```sh
repo=/workspace/lab-41
project=comma-return--0f263e--p02
scratch=$(mktemp -d)
git -C "$repo" archive "c7e6cf7:$project" | tar -xC "$scratch"
cd "$scratch"
python -B compass.py solve examples/pump.json --budget 8 --mode adaptive > adaptive.json
python -B compass.py solve examples/pump.json --budget 8 --mode fixed > fixed.json
python -B compass.py study --out run
python -B v0_probe.py
python -B verify.py
python -B figure.py
for f in run/*; do cmp "$f" "evidence/${f#run/}" || exit; done
python -B "$repo/$project/reviews/reproduction/probe.py"
```

全部 4 份研究数据逐字节重现。V0 比值为 80/81，偏移 −21.506289597¢。作者的独立 LP 测试和 CLI 同时重放，126 个结果与 HiGHS 的最大差值为 5.7144101×10⁻⁸¢。根音预算 8¢ 时仅 3/9 条回路达到 20% 改善，低于事前要求的 5 条。

## 独立认证与起始和弦

复验脚本通过 CLI 提取每组的逐音解。它单独从音名和纯律比计算三个目标音程，同时检查共同音、回归、首根锚定、各根音预算和环中每条边对应的可用不等式。从音高表得到可行上界，从闭环求和得到下界。全部 126 组通过核对，上下界最大间隔为 5.71441017×10⁻⁸¢。

**适用限制，中等。** BC-3 从 C 开始时，固定律的最大误差为 11.64128703¢，自适应为 6.62951535¢，改善 43.05170%。保持同一条环形弦序和同一预算，循环移动两步，从 Dm 开始并在 Dm 收束，两种模式都给出 7.64128703¢，改善为 0%（数值精度内）。在这里换首和弦同时改变了强制偏移为零的根音。建议报告最强改善时列明首和弦和锚定条件，将结果限于有指定开头的有序片段。新循环切点属于事后压力案例；原九段的拒绝结论可复验。
