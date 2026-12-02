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
