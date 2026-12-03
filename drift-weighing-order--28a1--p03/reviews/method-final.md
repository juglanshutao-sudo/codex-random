# P03 方法终审

独立方法评审人 `/root/method` 在 Linux 6.18.64 x86_64、CPython 3.12.14 上复核冻结提交 `e06f469f66b64b6fc86747a565d83182c7b6b6f4`。以下命令均在项目目录执行。

**登记的合成漂移、实际时刻回放和候选排程比较范围内通过。** 原反例为 4 次读数、约 10¹⁸ 的时刻、240 次单项式。在默认解释器限制下，终版完整导出 4321 位分子。第二个输入的分母也是 4321 位。两例均退出 0，重读 JSON 后逐值检查四个原始读数与直接计算的偏差均相等。

```sh
python3 -B -m unittest -q
python3 -B experiments/export_probe.py
python3 -B experiments/arrival.py | cmp - evidence/v3/arrival.csv
python3 -B weigh.py examples/transition.json | cmp - evidence/v2/transition.json
python3 -B budget.py examples/fixed-step.json | cmp - evidence/v3/fixed-step.json
python3 -B budget.py examples/fixed-duration.json | cmp - evidence/v3/fixed-duration.json
```

11 项测试通过，四次比对均一致。大整数和大分数的导出分别为 2,153,023 与 4,271,759 字节，探针报告 `exact=True`；无效 m=7 单独退出 2 并说明范围。纯整数输入的本机解析限制已在 README 载明。

原评审提出的换件模型已加入可运行例。八步排程中仅 B→A 晚 1/4 时，单位斜率的偏差为 1/8；每次 A 都晚时为 1/4。新增预算接口另对全部 144 组输入独立回放，取两种模式、两种时间尺度（1、4）、三种偏时（0、1/4、3/2）、c₁ ∈ {−2,1}、c₂ ∈ {1,−2}、容差 ∈ {0,1/4,2}。逐一比较 576 个候选的符号加权逐笔均差与公式、非递增时刻的拒绝、固定时长的首末实测间隔、最短合格方案，均吻合。这里的最短解在四个登记的 PTM 候选内选择。原两项方法意见已关闭。
