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

## V2　按题配对解释差距的缩小

依据三份独立 V1 评审，保留原预设四点与 CSV，新增 boundaries.py、两种选题分母和逐整数回落分析。逐题分类“旧题获救、同时新解、仅精确新解”，另列旧题项数缩短。在全部 38 步检验净差额恒等式；对 23→24 五题获救、一题同时新解、零题仅精确新解编写回归测试。运行命令：

```sh
python3 -B boundaries.py --out evidence > evidence/v2-boundaries.txt
```

23→24 的差距从 43 降至 38。全程共六个回落边界，可从 integer-transitions.csv 与 integer-events.csv 逐题追查。此轮未增加高 D 的独立全量校验。

## V3　独立组合表、参照例题和任意项数的单例证书

新增 audit.py，以各组合的最大分母为最后一项独立枚举 92,170 个长度 1…4 的短式，记录各上限的首个最短见证。贪心对照逐个试取候选分母。39 个 D × 4 个 K × 179 个目标全部吻合。对 18/23 既复现 Eppstein 的前三项和下一分母，又用模 23 余数集合独立排除 2…40 内任意项数的表示。对 5/12 的 2047 个非空子集完整枚举；以 11/20 比较首次可行和首次缩短。执行：

```sh
python3 -B audit.py > evidence/v3-audit.txt
python3 -B -m unittest -v > evidence/v3-tests.txt 2>&1
```

六项自动测试均通过。尚未独立终审。没有对 D>40 或 K>4 的总体成功率作估计，模 23 的全长度结论限于已证明的单例。
