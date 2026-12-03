# P02　文献问题终验

审查者 /root/demand，复验基线为 `2c25922eb260121f5c63bf366cc531eaaaa9eaad`。目标是检查 V1 的预注册终点仍可复现，以及相同数据在改用包含尖点的目标时是否出现预言的反转。

- 执行 `python -B laglab.py experiment --seed 71302 --reps 200 --bootstrap 999 --out /tmp/lag-review`。新生成的 target_summary.csv、target_lags.csv、structure_profiles.csv 分别与冻结附件逐字节一致。六种条件、十二个距离共 72 个目标格，用 γ(h)+Σ(bᵢ₊ₕ−bᵢ)²/[2(256−h)] 直接从位置偏移重算，最大差为零。对特定位置的二阶矩在固定尖点下会变，项目正确采用对同距点对取平均的量。[GSTools 原论文式 15、16](https://gmd.copernicus.org/articles/15/3161/2022/) · [逐滞后目标](../../../../../lag-contamination--713f--p02/evidence/run/target_lags.csv)
- 从仓库根运行 `python -B _lab/batches/20261202-713f199d/reviews/P02/literature-probe.py lag-contamination--713f--p02`。中央单点 +15 时，对潜在背景，Matheron/CH 的中位 MAE 为 0.89197100/0.10280298，降幅 0.88474627。改用包含该尖点的目标后为 0.11399238/0.82709273，降幅 −6.25568465。CH 的逐剖面胜出数从 200/200 变为 0/200。主终点仍依据潜在背景，新增内容明确列作探索性分析。[独立脚本](literature-probe.py) · [Cressie–Hawkins 研究问题](https://experts.umn.edu/en/publications/robust-estimation-of-the-variogram-i/) · [成对重评分](../../../../../lag-contamination--713f--p02/evidence/run/target_summary.csv)

V1 的目标依赖性意见已关闭。数据均来自预设的等距一维 AR(1) 剖面。[首次审查](literature.md)
