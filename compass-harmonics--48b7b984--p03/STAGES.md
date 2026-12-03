# 实验记录

## V0 · 最难环节

先写 PROTOCOL.md，再实现四项多项枚举、离散阈值和真实近似基线。从项目目录运行以下命令，保存原始 JSON。

```sh
python compass.py counts 4 0 4 0 > evidence/v0-observed.json
python compass.py power 12 3/8 1/8 3/8 1/8 > evidence/v0-balanced.json
python compass.py power 12 3/4 1/8 0 1/8 > evidence/v0-imbalanced.json
```

8 步手算例通过。n=12 的主假设两端均超过预定差值。此时仍欠小样本独立核验与全条件原始数据。

## V1 · 完整可复现工作流

增加可编辑设计、CSV/JSON 证据和故障诊断。下列命令在 Python 3.12.14 实跑。

```sh
python study.py --output evidence
python verify.py > evidence/verification.json
```

225 个设计格的轴向功效均等于独立二项分布展开。n=1…7 的每条有序路径（共 21,844 条）用复数步独立求联合频数与精确尾概率；并逐表测 90° 旋转。两个有效 CLI 调用和六个非法输入用例通过。保留 165 行 n=8 原始表。结果未覆盖实际移动轨迹、选择检验后的多重性或强制匹配检验大小；V1 待外部冻结审查。

## V2 · 评审修正与非随机极小样本

三位评审分别复核文献、路径递推和完整枚举，均确认 V1 主结果；方法与文献评审指出严格相同大小仍待比较，复现评审要求夹逼阈值。V2 先辨明“零功效”依赖非随机规则，再以 n=3 和 12 的两类得分各选一个可达尾率。对 α 微调 ±1/4ⁿ⁺¹（小于一个序列原假设质量），含边界的 p≤α 在等号处跳变。

```sh
python -B boundary.py evidence/v2-boundary.csv
```

n=3、q=1，方向最极端层在 α=1/16 达到非随机功效 109/256，向下微调即为零；轴向在 α=1/4 达到 7/16，向下微调即为零。n=12 的方向拒绝阈值由 40 跳至 36，轴向由 10 跳至 8。共 12 个原始探针。此步仍欠固定实际大小的比较。

## V3 · 等实际大小的功效

按评审事先指出的目标与边界分数，在同一个网格增加辅助随机化对照。正常 power 入口新增 --matched；网格保存原始条件、边界分数、边界层两种分布的质量和条件拒绝概率。使用精确分数，已实现可达大小的边界层概率为零。原始非随机数据继续重跑比对。下列命令可从项目目录执行。

```sh
python -B matched.py evidence/grid.csv evidence/v3-matched.csv
python -B compass.py power 12 3/8 1/8 3/8 1/8 --matched > evidence/v3-balanced.json
python -B compass.py power 3 3/4 1/8 0 1/8 --matched > evidence/v3-three.json
python -B verify_matched.py > evidence/v3-verification.json
```

450 个行规则的大小均精确等于目标 α。另法以二维格点递推方向分布、二项式展开轴向分布重算每一行的原有及等大小功效，12 个阈值探针也逐一核对。n=12 的 5% 等大小端点优势分别为轴向 34.96 和方向 56.95 个百分点；n=3 的有向备择得到不同的非零功效。三个独立评审对 V1 的预报与新输出一致。未引入真实轨迹或非均匀零分布。V3 作者核对完成，交主写者冻结以供独立复验。
