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
