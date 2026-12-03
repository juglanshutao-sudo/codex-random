# 终审一 · 固定步距与固定实测时长的排程选择

冻结提交 `e06f469f66b64b6fc86747a565d83182c7b6b6f4`。Linux x86_64，CPython 3.12.14。复核时将四个项目的 116 个文件逐个与该提交的 Git blob 哈希比对，再在独立临时目录运行以下命令。

**通过。** 初审要求的二次偏差、跨块阶比较、实际测量时长与负系数用例均有可重放结果。高、中优先级问题均已关闭。

```sh
python3 -B -m unittest
python3 -B experiments/arrival.py | cmp - evidence/v3/arrival.csv
python3 -B budget.py examples/fixed-step.json | cmp - evidence/v3/fixed-step.json
python3 -B budget.py examples/fixed-duration.json | cmp - evidence/v3/fixed-duration.json
```

11 项测试通过，三个输出与归档逐字节相同。等距 PTM 的一阶和二阶矩在 m≥3 时均衡，每个 A 的名义时刻平均为 (N−1)h/2。把 A 各晚 d 时，二阶矩差为 d(N−1)h+d²。取 h=1、d=1/4，即得到初审所列 29/16、61/16、125/16、253/16。若控制实际首末时长 T，首件 A 晚 d，末件 B 时 h=(T+d)/(N−1)，末件 A 时 h=T/(N−1)；此时不能沿用固定步距的增长解释。

追加独立参数 d=1/5、c₁=−3/2、c₂=1/3、容限 4/75。从字母 A 开始，每次拼接该串的补串生成四组排程。逐笔求 c₁t+c₂t²，再按 A、B 分组计算均值差，与 budget.compare 的 formula_bias、replay_bias 核对。固定 h=1/2 时四个偏差依次为 −4/75、16/75、56/75、136/75，仅八步正好达到容限。改为固定实际时长 20 后，逐组核实最后与最早时刻恰差 20；偏差依次为 53/50、157/150、53/50、157/150，无合格方案。八组均严格相等。

现有证据支撑的是指定公共多项式与逐次、固定 A 偏时的合成排程。真实仪器的噪声、瞬态和校准误差另需观测。指南延续原手册的等距条件，并明确说明给定模型下如何用容限挑选下一组。[NIST Gauge Block Handbook，第 54–55 页](https://emtoolbox.nist.gov/Publications/NISTMonograph180.pdf#page=54)
