# P01 · V1 独立复现与反例评审

评审人为 /root/replicate，独立于项目作者。代码冻结提交 `843739a422ec1f16f1e638e06427dd49007269a6`，项目树 `49d564c227c7072dca0e02a514f6d59abe3f9d55`。使用 Linux 6.18.64 x86_64、CPython 3.12.14、NumPy 2.3.5。复核在仅解包项目树的临时目录完成。

固定配置的 JSON 与 5,760 行 CSV 数据逐字节重现，5 项内建测试通过。独立实现从协方差矩阵直接抽多元正态，再用两组对比量的样本协方差估帽。固定独立随机种子 41733，在 n=96 时每情景另取 20,000 条。独立钟、A/C 共扰时，帽减基线的平均损失差分别为 −8.577（MCSE 0.024）和 +69.404（0.122）；解析值分别为 −8.593、+69.383。两项方向预测重现。以整数和有理数另算两世界的全部 24 项差分及方差，三个钟均由 8/7 增至 40/7。

**需修复的数值误差。** 在输入范围内设独立标准差为 [0.001,1000000,0]、载荷全零，V1 输出 A 的解析帽期望为 0；该值应为独立方差 0.000001。大方差相减丢失有效数字。建议用 σᵢ²+(λᵢ−λⱼ)(λᵢ−λₖ) 直接计算解析协方差，同时对实测三差分解与直接在线协方差做异尺度回归。应单独核验小信号相对误差。对白噪声之外的实际稳定度未作验证。

## 重跑

从仓库根目录执行。独立核验脚本及本次执行记录见 [核验程序](replicate-oracle.py) 和 [原始输出](replicate-evidence.txt)。

```sh
r="$PWD/_lab/batches/20261202-1369b9aa2b/reviews/P01"
d=$(mktemp -d)
git archive 49d564c227c7072dca0e02a514f6d59abe3f9d55 | tar xf - -C "$d"
cd "$d"
python3 -B -m unittest -v
python3 -B run.py examples/bench.json --json --raw replay.csv > replay.json
cmp evidence/report.json replay.json
cmp evidence/trials.csv replay.csv
python3 -B "$r/replicate-oracle.py"
```
