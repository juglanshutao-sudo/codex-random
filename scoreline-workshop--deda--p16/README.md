# 双泊松赛果台

从已有比分学习球队攻防，为下一场生成完整的主胜、平局、客胜概率及比分表。比赛结束后，录入或更正实际比分可以重算概率评分，原预测会随回执保存。适合会维护 CSV 的赛事记录者做赛后复核。

## 三步复现

在本目录运行，已验证 Python 3.12.14。安装依赖后可完全离线工作。输出路径须尚未存在；选择新路径可并存保存多版结果。

```sh
python -m pip install -r requirements.txt
python scoreline.py run --data data/matches.csv --cutoff 2023-08-01 --out my-run
python scoreline.py predict --model my-run/model.json --date 2023-08-11 --home 'Burnley FC' --away 'Manchester City FC' --grid 6 --out fixture.json
python scoreline.py record --input fixture.json --home-goals 0 --away-goals 3 --out result.json
```

若为真正的下一场建模，执行 `python scoreline.py train --data data/matches.csv --cutoff 2024-05-20 --out latest.json` 可使用两季全部 760 场，然后在 `predict --model latest.json` 中指定新对阵及日期。

更正一次录入时，给 `record --input` 传入上次的 result.json，给 `--out` 一个新文件名。每次追加修订，重算新比分的指标，原预测、旧分数均可回读。[演示预测单](evidence/fixture.json) 的伯恩利为冷队；演示故意先输入 1–3，再改为实际的 0–3。对应[首次录入](evidence/entry.json)、[更正回执](evidence/corrected.json)。

训练数据更正时复制并编辑 CSV，再执行 `run`。改动训练段会产生新模型；改动留出比分仅改变数据摘要、逐场和汇总评分。表头必须与样例一致；日期用 ISO 格式，主客名称使用统一拼写，比分为 0–99 的整数，一行一场已完赛比赛。相同日期、主客队的重复组合将报错。导入单一赛事；名称需由记录者统一。

## 模型与读数

两个进球数在给定参数下相互独立。客队对数进球均值为联盟截距 + 客队进攻效应 + 主队失球效应。主队则使用同样的攻守项并加主场优势。失球效应越大，对手预期进球越多。所有队效应以零为中心作 L2 收缩，默认系数 8。主客角色各加一条联盟水平的 1 球伪观测，确保全零数据也得到有限均值。基线只用同一训练段的主客均值，采用同样平滑。预测单标出未见球队，其两个球队效应均为零。训练数据摘要依据规范排序的解析记录计算。

`predict` 的矩阵按主队进球分行、客队进球分列，默认 0–6。矩阵之外的概率单列在 `outside_grid`；两队的均值同时定义所有非负整数比分的概率。胜平负由比分差的 Skellam 分布计算。记录任意合法比分时都直接计算联合泊松负对数概率。模型与回执保存 SHA-256 便于检测意外编辑，摘要不证明数据来源真伪。

|留出 2023–24 的 380 场|精确比分负对数损失|胜平负负对数损失|三类 Brier 总和|
|---|---:|---:|---:|
|球队攻防|3.21977|1.00092|0.59691|
|主客均值基线|3.25142|1.05742|0.63897|

三项都是逐场算后取平均，越小越好。2022–23 共 380 场用于训练；截止日当天及以后全部留出。108 场至少涉及一支新队。球队模型的主指标改善 0.03165，仅代表这一组固定赛季。冻结整个赛季会错过状态变化，条件独立会低估或高估特定比分；数据没有阵容、伤停、比赛内事件或业余联赛样本。[逐场预测 CSV](evidence/demo/predictions.csv) · [冻结模型](evidence/demo/model.json) · [指标与摘要](evidence/demo/report.json)。

## 数据、需求与验证

收录 openfootball 的 2022–23 与 2023–24 英超 `en.1.json` 最终比分，由主控按原 Git blob 核验。原始 blob ID 在 [source.txt](data/source.txt)，数据遵循 [CC0 1.0](https://github.com/openfootball/football.json/blob/master/LICENSE.md)。依赖 NumPy 与 SciPy 均为 BSD-3-Clause，版本见 [requirements.txt](requirements.txt)。

[立项、问题和四项实际参照](docs/design.md) · [V0 探查](evidence/v0.json)。执行 `python probe.py` 重现分割与截断压力探查，`python verify.py` 通过正常命令入口重跑留出、回填、编辑和异常路径；已运行结果见 [验证记录](evidence/verify.txt)。
