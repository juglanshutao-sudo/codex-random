# 双倍收镖簿 · Checkout Notebook

还剩 45 分、两轮机会。你可以打单倍 5，留双倍 20，也可以尝试先打单倍 13。每次由你决定瞄准哪个区，程序按当前投手的命中分布抽取实际落区。零分只有落在双倍或内红心才算赢。打过头、剩 1 分或用其他区域打到零，整轮得分作废。

## 开局

在本目录使用 Python 3.10 或以上版本，只需标准库。默认是两轮 45 分练习，用完所有轮仍有余分就结束。可选 2–170 分、1–6 轮，每轮至多三镖。种子省略时每次开新局；指定同一种子和相同行动可重放同局。

```sh
python3 darts.py
python3 darts.py play --score 45 --visits 2 --seed 1 --save my-leg.json
python3 darts.py resume my-leg.json
python3 darts.py replay examples/club-leg.json
```

| 在 aim> 后输入 | 用途 |
|---|---|
| S13、D16、T20 | 瞄准单倍、双倍或三倍；每种编号 1–20 |
| SB、DB | 外红心 25、内红心 50；DB 可用作双倍 25 收镖 |
| hint、odds D16 | 查看最佳三种首镖，或指定目标的整局成功率和落区分布 |
| compare | 比较同一投手在当前局面采用两种策略的成功率 |
| history、save PATH、quit | 看逐镖账、保存或离开；使用 --save 时每镖自动保存 |

英文终端接受小写。当前回合起分、余分和手中剩镖都显示在记分行。比如从 32 先打中 S16，余 16。次镖打中 T20 会回退到 32；打中 S15 会因剩 1 回退；打中 S16 则是非双倍清零，也回退。下一轮 D16 正好收镖。[实际终端运行截图](evidence/terminal-checkout.png)

## 如何读胜率

```sh
python3 darts.py advise --score 45 --visits 2 --aim S5
python3 darts.py compare --score 45 --visits 2
python3 darts.py advise --score 170 --visits 1
```

合成 club 投手在 45 分两轮下，自适应策略首选 S13，限期收镖概率 86.643%。一套每次按理想命中选最短合法路线的基线首选 T13，整局为 80.927%。两者都观察实际落点并重新决策；比较固定投手、余分和轮数。单独指定 S5 后若采用最优后续决策则为 86.173%。这与一路执行基线策略的概率是两个不同问题。[逐项输出](evidence/v3-policy.txt)

教练在每个局面枚举 62 个目标，为每种可能落区累加其概率乘以后继最优值，以在轮数耗尽前收镖为目标。状态同时保留本轮起点、当前余分、余镖和含当前轮在内的剩余轮数。爆镖立刻结束当前轮。相同最终机会的建议依次偏好本镖收镖、本轮收镖和本镖爆镖风险较低的目标。概率使用双精度，比较并列时取十三位小数。理想基线在最短路线等长时按程序中固定顺序择一，当前轮无路线时取最高且不会爆镖的理想得分。它是一套公开可复现的程序基线。

## 使用自己的训练记录

每次投掷登记瞄准区和实际命中区。偏出板或掉镖记作 M。用 `profile` 将训练记录变成游戏和教练同时读取的 JSON。新文件能拷贝到别处使用。保存游戏也会嵌入当时的完整投手参数。

```sh
python3 darts.py profile examples/drill.csv my-profile.json --name "Tuesday practice"
python3 darts.py play --score 32 --visits 2 --profile my-profile.json
python3 darts.py advise --score 32 --aim D16 --profile my-profile.json
```

[CSV 格式样本](examples/drill.csv) 中的全部 20 镖均为合成演示。瞄 D16 的十镖里八枚中 S16、一枚中 D16、一枚脱靶，因而模型在该区使用 80%、10%、10%。每个有记录的目标直接使用其原始频率，未记录的目标沿用 club 合成分布；输入检查会报告坏行行号。也可直接写 [整数权重 JSON](examples/inside.json)。每种落区用正整数权重，程序逐目标归一化。复杂模型可为所有 62 个目标独立配置。权重是练习假设，小样本的点估计可能很不稳定。没有纳入疲劳、跨镖相关性、板内连续坐标或对手局面。

## 对照与验收

项目服务想练习“若没打中，下一镖怎么选”的玩家。改进目标是把纸上收镖路线变成有真实选择、偏镖后果和可重放终局的练习。项目不请求联网或收集训练记录。来源于 2026-12-01 至 02 实际查阅的规则、赛事报道及算法资料，以下均仅用作事实核验和方法参照。

- UKDA《General Playing & Tournament Rules》2.2–2.5 定义双倍、牛眼和三种爆镖。本作的实际落区结算按条文检查；回合限额是训练设定。[UKDA 规则](https://ww2.ukdartsassociation.com/membership/policies/general-playing-tournament-rules.php)
- PDC 对 2025 年 12 月 12 日世锦赛的报道记载 Rob Cross 完成 170 分收镖、Cristo Reyes 完成 167 分收镖。以这两个公开分数通过实际游戏入口验证，分别构造 T20 T20 DB 与 T20 T19 DB。报道没有指定 Reyes 的投掷顺序，示例顺序为本项目的合法构造。[PDC 赛事报道](https://www.pdc.tv/news/2025/december/12/van-veen-and-cross-advance-ally-pally-harrysson-stuns-smith/) · [可重演的分数核对](evidence/match-routes.txt)
- Haugh 与 Wang 的论文摘要及作者实现说明将投手能力与状态策略结合。实现说明列出连续位置网格、单人 DP 和双人零和求解。本作只对离散 62 目标下的有限轮单人练习求解；用户可用逐镖数据替换误差分布。没有使用作者代码、职业数据或其估计参数。[论文](https://arxiv.org/abs/2011.11031) · [作者实现说明](https://github.com/wangchunsem/OptimalDarts)

运行 `python3 -B -m unittest -v`。测试覆盖 2–170 的全部余分与 1–3 支剩余镖数的理想可达性、手算分数树、偏镖、三类回退、第三镖结算、胜负、重开与损坏存档。例：170 在一轮的合成命中机会为 0.36 × 0.36 × 0.18 = 2.3328%；169 在一轮不可达。所有程序、练习数据及终端记录均由本项目生成。[迭代记录](STAGES.md) · [独立复验](../_lab/batches/20261201-f9ea0616/reviews/P10-review.md)

项目号 20261201-f9ea0616-P10，负责人 /root/p10，目录 dart-finish--f9ea--p10。
