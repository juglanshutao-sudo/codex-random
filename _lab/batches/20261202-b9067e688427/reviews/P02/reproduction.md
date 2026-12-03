# P02 独立复现与反例审查

批次 20261202-b9067e688427，V1 冻结提交 `faabd524622a084894808943a13d246a1e8e0abc`。审查者为独立工作代理 `/root/review_reproduce`（第 3 席），未阅读其余评审结果。在 /tmp 内复制冻结项目后运行；Python 3.12.14、SciPy 1.17.0、Matplotlib 3.10.8，绘图缓存位于 /tmp。

```sh
python3 v0.py > replay-v0.txt
python3 experiment.py --out reproduced --plot > replay-experiment.txt
python3 verify.py --scipy > replay-verify.txt
python3 mcnemar.py table 12 7 1 1 > reproduced/published-table.json
python3 mcnemar.py witness --max-n 20 > reproduced/witnesses.json
diff -qr demo reproduced
cmp replay-v0.txt evidence/v0.txt
cmp replay-experiment.txt evidence/experiment-v1.txt
cmp replay-verify.txt evidence/verification-v1.txt
```

所有比较为退出码 0。915 行网格的 SHA-256 为 `734b3ee1d401644fefb0149f36d3b82c12450bd3cecd4812bdbac48010e9c84d`。原核验重新检查 2,047 个方向序列与 1,890 个 SciPy 比较。5% 阈值首次翻转的样本量为 mid-p 7、精确法 8。独立脚本 [reproduction-check.py](reproduction-check.py) 直接按公平二项各格概率质量排序，分别计算更极端与相等质量，在中心格使用事先说明的约定。用 Bin(d,q) 的精确概率给拒绝集合加权。命令 `python3 /path/to/P02/reproduction-check.py` 与原网格 915 行的两种拒绝率分数全部相符。

**需要改动的 CLI 边界。**

1. `python3 mcnemar.py sweep --d-min 1 --d-max 1 --q 1/2 --alpha 1/2` 退出 1，抛出 `IndexError: list index out of range`。两个可能结果的精确 p 都是 1，mid-p 都是 1/2。按 p≤α 拒绝，精确法接受区为 [0,1]，mid-p 接受区为空。两个拒绝率应分别为 0 与 1。此处影响其他给出空接受区的合法阈值；请明确编码空区并复测等号、略低、略高三种输入。
2. `python3 mcnemar.py sweep --d-min 256 --d-max 256 --q 0.1234567890123456789` 在 Python 默认整数十进制位数配置下退出 1，序列化精确分数时抛 `ValueError: Exceeds the limit (4300 digits) for integer string conversion`。d 和 q 在文档范围内。可实现适用于允许大小的十进制格式化，或明确公布计算预算并在开始输出网格前给出可恢复的诊断。复验时需让默认 Python 进程读取修正版输出。

**结论：预注册网格与文章数值通过复现，通用参数入口需复修。** 两个失败命令均由同目录独立脚本重放。
