# 阶段与复现

## V0 · 单个风险是否存在

目标是在独立的极小程序中暴露序号代替实际时刻的错误。输入为 `examples/v0.json`，每条指定顺序、A 延迟、单项式次数以及事前手算的均值偏差。执行 `python3 -B experiments/v0.py > evidence/v0/result.csv`。结果四条均命中。滞后 1/4 的 A 仍处在相同序号，线性偏差已从零增至 1/4。尚未覆盖跨块阶、复合漂移与任意时刻。

## V1 · 从计划到逐项偏差

加入独立 CLI、显式时刻入口、三种同长度基线、均衡检查、分数原始读数与逐项归一化矩证书。依次执行下列命令。五组单测通过，150 次注入均通过，m=3 的 PTM 首次失效在三次项，偏差 −12。固定 A 偏时时增加块阶未抵消线性残余。结论标签为“理论条件下得到复现，合成偏时模型中存在反例”。待独立评审指出可操作缺口，实测仪器与噪声尚无实验数据。

```bash
python3 -B weigh.py examples/eight.json > evidence/v1/eight.json
python3 -B weigh.py examples/late.json > evidence/v1/late.json
python3 -B weigh.py examples/timestamps.json > evidence/v1/timestamps.json
python3 -B experiments/sweep.py > evidence/v1/sweep.csv
python3 -B -m unittest -v > evidence/v1/tests.txt 2>&1
```

## V2 · 位数边界与换件见证

评审的方法组复现了合法输入在导出时触碰 4300 位限制。先用其输入重现原版退出 1，见 [原始诊断](evidence/v2/before.txt)。修正分数编码，用 Decimal 从整数精确构造十进制字符串，保留旧版分数字符串协议。加入单测及真实 CLI 探针，分别检查 4321 位分子、同时含 4321 位分子分母、以及无效块阶。大数两例完整导出并逐笔核对，退出 0；无效输入退出 2。完整大输出可重建，保存文件摘要及字节数便于核验。另按方法评审构造仅在 B→A 时晚读的八步样本，线性偏差由每次 A 均晚的 1/4 变为 1/8。七组单测通过。二次漂移对测量总长的依赖留待 V3。

```bash
python3 -B experiments/export_probe.py > evidence/v2/export.txt
python3 -B weigh.py examples/transition.json > evidence/v2/transition.json
python3 -B -m unittest -v > evidence/v2/tests.txt 2>&1
```

## V3 · 同步距、同实际时长与二次残差

回应文献评审的二次反例，增加带容限的排程比较器 `budget.py`。每个候选将解析式 c₁d+c₂[d(N−1)h+d²] 与逐笔读数回放相互校验，再按 |偏差|≤容限挑选最短计划。分开控制名义步距和实际首末时长，并对末件 A/B 的差别修正步距。方法与复现评审提供的首个失效阶闭式、仅 B→A 的偏时算式也写成可执行交叉检查。负系数、非 1/4 的 d、恰好等于容限、无合格及无法保持时序的输入均已复测。19 条独立公式检查、8 个预算候选、11 项单测通过；V1 的 3 份逐笔输出、150 格扫描和 V0 四个风险样本逐字节重放。结论标签为“固定步距、每次 A 固定偏时的合成模型下证实二次残差；实测仪器与不确定度仍待外部数据”。独立终审待签。

```bash
python3 -B budget.py examples/fixed-step.json > evidence/v3/fixed-step.json
python3 -B budget.py examples/fixed-duration.json > evidence/v3/fixed-duration.json
python3 -B experiments/arrival.py > evidence/v3/arrival.csv
python3 -B -m unittest -v > evidence/v3/tests.txt 2>&1
python3 -B experiments/v0.py | cmp - evidence/v0/result.csv
python3 -B experiments/sweep.py | cmp - evidence/v1/sweep.csv
for name in eight late timestamps; do python3 -B weigh.py "examples/$name.json" | cmp - "evidence/v1/$name.json" || exit 1; done
```
