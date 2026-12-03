# 错打复核台

定向越野赛后，裁判拿到原始刷卡下载表时，需要说清楚「第二次过 31 的证据是哪一行」。这个离线命令行工具逐次标记应访位置，把它们与同一卡次按原序对应。赛道按组别提供；已有指派始终保留，分叉歧义和错序证据供裁判查看。只审查控制点顺序，比赛最终资格与排名由赛事系统处理。

## 开始复核

需要 Python 3.10 或以上版本，运行时仅使用标准库。进入项目目录执行：

```sh
python verdict.py examples/event.json examples/punches.csv --run WRONGLINE
python verdict.py examples/event.json examples/punches.csv --run DOUBLE --route 环线 --witness 2
python verdict.py examples/event.json examples/punches.csv --json > review.json
python -m unittest discover -s tests -v
```

第一条显示已指派 A 的卡次缺第 2 访，而 B 的三个点全部能对应。裁判可据此检查分叉地图或指派册。第二条让重复打 31 的两条记录互换作用；第 2 种解释以 CSV 第 35 行满足第三访，第 34 行成为额外实打。查看[十次示例的完整文本](examples/review.txt)和[第二种解释的 JSON](examples/second-witness.json)。

## 自带数据

1. 复制 [event.json](examples/event.json)。`courses` 为有序路线表，按站位逐一写字符串，重访需再写一次同码。`classes` 限定该组所有候选线。`runs` 按卡次命名，填写卡号、组别、原指派或 `null`、资料来源 `raw` / `filtered`；可填裁判附注 `note`。分叉写为多条独立的完整路线。现场批准备用码时，用 `{"code":"45","also":["145"],"reason":"设备记录编号"}` 表示适用的单个站位。
2. 从卡下载记录整理 [punches.csv](examples/punches.csv)，固定表头 `run,card,code,time`，保留每一次控制点刷卡和原始顺序。此表只含赛道站码，起点、终点、清卡及检查记录在整理时另存。时间采用含日期与时区的 ISO 8601，跨午夜填实际次日，即使同秒也按行序。允许多卡次交错，同卡多趟须在清单中分别建卡次并按来源分割。不能仅凭卡号重建其趟次。
3. 执行复核并留存原始两文件。JSON 含文件字节的 SHA-256、原始行号、站码、打卡时间、每访主/备用码以及未用实打。任何一份输入改变，重放时先核对散列。未指定线路时每线给第一种见证。切换任意见证需同时给出卡次和线路。

`raw` 指整理者确认控制点下载完整。若只能取得已配准的分段表，应标 `filtered`，工具会保留对齐并挂起卡次结论。CSV 错误、时间倒退、指派与组别不符、见证越界等返回状态 2；复核报告成功生成返回 0，缺访本身也会生成报告。没有刷卡行的卡次提示重新核对读卡来源。

## 读懂两类歧义

- 同一路线：最大化保持先后的一一对应访数。每个位置和实打行至多各用一次；同样长的配对全部计数，包括两种解释选择不同缺访位置的情况。排序先取较早应访，再取较早实打。空配对只有一种。未匹配站位旁列出同码实打，以及它已被哪一访使用，或它落在可插入次序之外。
- 不同路线：列出所有顺序完整的候选和缺访数最少的候选。缺访数是绝对个数，各路线长度可能不同；它只提示该复核哪些线路。已指派仅按该线判顺序，未知指派即使仅有一个完整候选也要由裁判确认。
- 两个后缀动态规划表保存最长匹配长度和不同最优配对数。跳过左右位置的两族有交集，计数时扣除同时跳过的一族；匹配两位置的分支与它们互斥。查询第 k 种见证时按各分支大小跳过整族。单线时间和空间量级均为 O(应访数 × 实打数)，每次限 100 万状态格。解释数和序号用十进制字符串写入 JSON，避免电子表格或 JavaScript 舍入大整数。

## 立项与取舍

埃德蒙顿定向俱乐部的电子卡教学用额外刷点及错误顺序区分两种结果。澳大利亚首都地区定向协会的现场手册记录同组 A/B 赛道自动分配失败后要人工调整。设计参照和外部链接由本批专项调研员查读，开发者据其提取的工作流程设计复核工具，未在这三款软件中操作实赛。[埃德蒙顿教学](https://www.orienteer.ab.ca/skills-and-techniques/how-to-use-sportident/) · [ACT 操作手册](https://act.orienteering.asn.au/resources/event-management/metro-twilight-computer-operation-manager-guide/)

| 参照 | 研究员查读的部分 | 此工具解决的差距 |
|---|---|---|
| [MeOS](https://melin.nu/meos/en/show.php?base=4619&id=4612) | 卡和赛道对照、额外打点、人工说明 | 每种最优逐孔对应有稳定序号，可从报告回查 CSV 行 |
| [SPORTident Orienteering App](https://docs.sportident.com/products/software/orienteering-app) | 精确分配与人工选线 | 输出同组每条候选线，即使未知线路有多个完全匹配 |
| [SI Simple](https://sourceforge.net/projects/sisimple/files/Documentation/LightweightSI.pdf/download) | 从下载记录推测赛道、导入线路 | 从等价线路表离线复核重复站与顺序，保留原始实打证据 |

**技术取舍。** 重访时站码相同而应访位置不同，一次打点最多使用一次。必须计数不同的「应访位置、刷卡行」配对，跳过无关记录的不同操作顺序不能增加解释数。同组赛道与单条线内部的多种对应是两层歧义，分别报告。备份站码需在对应站位明确指定并注明依据。无法取得完整原始数据时保留资料缺口。

**验收。** 额外站可夹在正确路线中，错序不能通过；同一读数不会补成两访；追加补打能恢复完整线路；两分叉同样匹配时保留并列；已指派不因另一线更像而改变；同卡两趟与跨午夜记录分别处理；裁判可重放任一最优对应。原生输入为 JSON 线路/卡次表及等价的原始控制点 CSV。起终点、超时和无序积分赛须按赛事规则另审。

[示例来源与许可](examples/SOURCES.md) · [V0 核心试验](docs/evidence/V0.md) · [V1 端到端记录](docs/evidence/V1.md)

## 跨所有解释复核一条实打

```sh
python verdict.py examples/event.json examples/punches.csv --run DOUBLE --route 环线 --certainty
```

V3 同时计数匹配点之前与之后的最优对齐。固定一个应访点和一条实打后，将两侧解释数相乘，再按行或应访点相加，便能回答它在多少种全局最优解释中出现，无需遍历所有轨迹。示例的第 34、35 行各被两种解释中的一种采用，第 32、33、36 行则两种解释都需要。JSON 还提供逐访的分子和分母。V2 修正了空筛选值意外显示全赛事的错误；空卡次与空线路现在退出 2。[复核清单](examples/decision-certainty.txt) · [13 项回归](docs/evidence/V3-tests.txt)

[独立评审与修复复验](reviews/README.md)

[本批数据、作品材料和依赖的来源与使用条件](../_lab/batches/20261202-05fda3b412/sources.md)
