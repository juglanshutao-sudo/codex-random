# 阶段记录

## V0　贪心失败与等号端点

从 examples/design.json 读取 5/12，以独立穷举作为参照。运行 `python3 -B risk_probe.py > evidence/v0.txt`。D=6、K=2 时贪心下一分母为 12，组合 (4,6) 命中；D=12 时两种二项表示均成立。判据为命中 (4,6) 且贪心只在第二个上限内归零。未验证一般输入或最短搜索剪枝。

## V1　配对搜索、边界与复算

加入 lab.py 的求解和整表扫描、可重放的 JSON 记录以及两种 CSV。测试对 2≤D≤12、K=1…4 的全部输入用 itertools.combinations 独立枚举，比较字典序最小的最短解；对输出各步用 Fraction 回算。命令与原始输出：

```sh
python3 -B lab.py solve 5/12 > evidence/witness.txt
python3 -B lab.py solve 5/12 --json > evidence/witness.json
python3 -B lab.py scan --out evidence > evidence/v1-scan.txt
python3 -B -m unittest -v > evidence/v1-tests.txt 2>&1
```

四个采样上限共 716 对结果。数据全为自行确定性生成，无随机种子。等待独立复核。大 D 区间的完整穷举交叉验证、逐整数阈值和目标之间的差异尚可深化。
