# 押色 · Carbon Escrow

两位印刷师竞逐六张风景版。你刚用 5 赢得《山口》，眼前的 4 分可以立刻入库。也可以挂上晒架，公开押对手会赢下一轮。对手知道你押了谁，愿意配合吗？

**双人，六轮，纸牌可独立游玩。** 打印 [牌组与桌面](print/deck.pdf) 三页及 [桌边规则](print/rules.pdf) 一页。A4 单面实际大小打印，底部校尺应为 50 mm。沿牌格虚线剪出 21 张 63 × 82 mm 牌与标记，保留第三页下半张作晒架和账页。每人六张竞价牌，另有六张版、两张预测牌、一张套准印。需不透光纸或牌套，以及一支笔。牌值也以文字、笔画方向和数量区分。

![六幅牌面和标记的印样](evidence/deck-1.png)

## 打开即可使用

- 两人各在桌上暗选一张竞价牌，同时翻开。较大者得版；同价由持套准印者得版，随后将印交给对手。
- **先清旧架，再处置新版。** 挂版者猜中，得旧版的双倍分；猜错，其对手得原值。新版的赢家可收原值，或挂版押下一轮获胜者。末轮必须入库。同分和局。
- 洗版后同时公开本轮和两张预告。已出的竞价牌保持公开。记录六版顺序即可安排换座复盘。
- [离线桌边记分器](index.html) 可直接在桌面浏览器中打开，保留相邻的 src 与 print 文件夹。用页面上的版单代替纸牌堆，两人仍在桌上暗选竞价牌。每轮点入已翻开的两张牌，再点收版或挂版。刷新可恢复已结轮次；提交前的选牌可重新点选。存储受限时可导出 JSON。
- 「指定复盘版序」接受六个不同数字，例如 `426153`。局谱可通过「读入局谱」继续或核对；「同版重赛」保持版序并交换起始持印者。两名玩家自行交换 A/B。复盘公开旧牌序会改变信息条件。

## 三份可编辑的完整对局

| 局谱 | 牌序与用途 | 炭黑 ∶ 朱砂 |
| --- | --- | --- |
| [夜班](examples/01-night-shift.json) | 426153。炭黑首轮获《山口》却押对手。次轮押中，朱砂新挂 2。第三轮同时有旧版转手与新版入库。 | 26 ∶ 5 |
| [全收](examples/02-bank.json) | 相同牌序、出价与持印者，全程入库。可逐轮更改一项动作观察分差。 | 15 ∶ 6 |
| [套准](examples/03-register.json) | 162534。六轮同价，套准印交替，旧版仍按判出的赢家结算。 | 10 ∶ 16 |

[逐手账本](evidence/transcripts.txt) 给出版值、双方出价、归属、动作、结算、架上版、持印者与累计分。三局为作者安排的复演；另有 900 局固定策略程序对赛。尚无两位真人同桌或实物打印测试。

## 机制与参照

决策的价值来自下一轮的公开预测。双方各剩一张牌时可以推知赢家，因而第五轮挂版有确定得分的机会。在更早的轮次，对手可以主动拆掉你的预测。对比方法、实测均值和反例见 [迭代记录](iterations.md)。

- Goofspiel 的公开奖牌与同时一次性投标是出发点。标准规则的一种处理会弃掉平局奖牌，本作把平局变成转移套准印的时机，令旧版能及时清架。[Ross 论文](https://www.cambridge.org/core/journals/journal-of-applied-probability/article/abs/goofspiel-the-game-of-pure-strategy/CB85A022644C516D0D59BFAEF91B69AE) · [规则研究](https://nottingham-repository.worktribe.com/OutputFile/975009#page=18)
- High Society 用剩余现金最低者失去胜利资格，让出价的代价持续到末轮。押色把这种压力放到固定的一套六张手牌上，最后一张会暴露第五轮的确定预测机会。[出版方介绍](https://store.asmodee.com/products/high-society)
- For Sale 将买房和卖房分成两阶段，取得资产之后还有第二次决策。押色把兑现窗口缩短为相邻两轮，挂版者可选收下或将兑现权押在下一次亮价上。[作者页](https://dorra-spiele.de/for-sale/) · [IELLO 的两阶段规则](https://iello.fr/for-sale-arrive-dans-les-mini-games/)

## 复现与编辑

在项目目录运行。纸面游戏与已生成 PDF 无需安装依赖，运行网页版无需联网。按页编辑 HTML/CSS，六种风景由 [可编辑的矢量路径和线网](src/prints.js) 绘制，规则引擎在 [game.js](src/game.js)。

~~~sh
python src/v0.py
node src/check.cjs
node src/replay.cjs examples/*.json
node src/crossplay.cjs > /tmp/carbon-crossplay.csv
~~~

构建与界面验证使用 Python 3.12、Playwright 1.62、PyMuPDF 1.26.6、Chromium、系统 Noto Sans/Serif CJK SC。Node.js 24 验证通过。复核脚本开启临时本机回环端口，只使用本项目文件。

~~~sh
python src/render.py
python src/table_check.py
~~~

构建输出 3 页牌组与 1 页规则，每页实测约 594.96 × 841.92 pt，PDF 嵌入中文字形。四张 [PDF 渲染图](evidence/) 和 [桌面](evidence/table-desktop.png)、[手机](evidence/table-mobile.png) 截图来自实际成品。图形、玩法文本、程序为本项目原创，未复制参照作品素材。Noto 字体使用 SIL Open Font License。项目按仓库现行授权分发。设计过程采用 Codex Designer 自主创作分支的四方向比较、实际渲染与盲审流程。负责人为 P09，目录为 carbon-escrow--60acf055--p09。

## 单手复盘

六轮结束后，在「这一版值得挂吗？」选择第 1–5 轮。每种收版动作各有一组 A∶B 终分，旁边给出从当轮赢家角度计算的分差变化。上方的组合数枚举当时两边的剩牌和套准印；对手可以策略性出牌，所以组合数不能直接解释为实际胜率。第六轮只能入库。

例如读入「夜班」，选第 2 轮。当时余牌能构成 A 胜八组、B 胜八组；实际赢家为 A。朱砂原本押自己，终局为 26∶5。如改为入库，终局变成 24∶7；改押 A 则为 24∶9。两位玩家也能在纸面把这一版的原入账划到旁格，按实录的下轮赢家重记，再与原分差对照。[实际复盘画面](evidence/replay-decision.png)

[独立审查与修正](REVIEW.md) · [历次实验和限制](iterations.md)
