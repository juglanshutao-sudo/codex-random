# Escrow Almanac · 封标年鉴

两位档案员用九枚筹码经历三幕九场同时拍卖。下一件藏品值多少，取决于对手还付得起多少，以及它能否补齐你的整套收藏。可独自挑战馆藏员，也可交换文件与另一位玩家通信对局。

## 开始单人战役

需要 Python 3.9+ 和本地文件系统。在项目目录运行以下命令，玩家执 A 席。

```bash
python3 auction.py new almanac.json --seed 37
python3 auction.py bid almanac.json 1
python3 auction.py show almanac.json
```

每次执行 `bid` 推进一轮。所有命令重新打开文件并从事件重建状态，今天下单，明天可以从同一文件继续。查看 `remaining_lots` 规划预算，`ledger` 列出已结算的报价、赢家和实际获分。最后两件拍品可运行 `python3 auction.py analyze almanac.json A` 比较每种出价的保证分差及最坏对手报价。`show evidence/sample-match.json` 可直接回放已结束的样局，在该参数前加上 `python3 auction.py`。

## 规则

- 双方从零分、九枚币、零藏品开始，A 持平局优先权。公开目录分入藏、养护、展览三幕，每幕三件。入藏与展览各有潮、星、野三册，养护有两潮一野。每幕内顺序和分值标签按种子重新编排。
- 每轮双方独立报出零至现有全部币的整数。无论是否得标，都付出报价。高价得标，平价由优先权持有者得标并将优先权转给对手；其他轮次保留优先权。
- 赢得拍品立即获得目录基本分。每集齐一套潮、星、野追加四分，每册只能计入一套。九轮后总分高者胜，同分和局。未花币无结算价值。
- 离线 B 从公共信息计算早中盘策略，包括当前拍品、成套机会、预算、剩余轮数和优先权。最后两轮使用纯策略保证分差。穷举给出所有对手动作中能兑现的保守下界，零和混合策略均衡可能更高。没有机器学习或外部模型。

## 双人通信对局

协调人保存单份公共局档并串行登记事件；两人用其最新副本生成订单。公开摘要可单独交给协调人。双方摘要登记完成后才交付含报价与随机盐的订单文件。不要把私单目录和公共局档打包交换。命令示例让同一台机器轮流模拟双方操作。

```bash
python3 auction.py new mail.json --mode mail --seed 19
python3 auction.py seal mail.json A 2 a-round1.json
python3 auction.py seal mail.json B 1 b-round1.json
# 分别将下方 HASH_A、HASH_B 替换为上两步各输出的 64 位十六进制摘要
python3 auction.py commit mail.json A HASH_A
python3 auction.py commit mail.json B HASH_B
python3 auction.py open mail.json a-round1.json
python3 auction.py open mail.json b-round1.json
python3 auction.py show mail.json
```

每轮使用新私单文件名。私单丢失将无法打开相应承诺；玩家须保留私单至该轮结束。SHA-256 承诺绑定对局、轮次、席位、报价和 256 位随机盐，保护揭封前的保密性与承诺一致性。玩家身份由通信渠道确认，本地档案不具备对恶意协调人的签名认证。纸笔玩法可运行 `python3 auction.py paper mail.json A` 打印空白报价单，双方折好后交换并同时展开，再按上述规则记账。附有[真实生成的报价单](evidence/paper-order.txt)。

## 验证与制作

运行 `./verify.sh`，在临时目录走完两局九轮比赛，检查错盐、提前揭封、旧单复用、局档篡改、存档重开、种子与残局。 [验收输出](evidence/acceptance.json) · [立项与三份实读参照](DESIGN.md) · [阶段记录](STAGES.md)

核心机制和实现为本批原创。参照 OpenSpiel 的 Goofspiel 实现用于比较同时行动和评分模型，boardgame.io 用于比较阶段限制，python-chess 用于比较动作谱的重放与导出。本作局谱仅保存一条主线。Python 标准库即可复现。局档变更以同目录临时文件替换并加互斥锁；执行被外力终止后若遗留 `.lock`，先确认无人正在操作该文件，再移除遗留锁并核对 `show`。

## 尾盘研究桌

运行 `python3 auction.py equilibrium evidence/mixed-endgame.json` 可研究一局真实可重开的第八轮。输入也可以是自己打到最后两件的局档。矩阵行是 A 的报价，列是 B 的报价，从零开始；每格给出最终 A 分数减 B 分数。末件时未花的钱无价值，双方全付均为弱占优策略，故两轮终局可化为一张表。

种子 25 的样局中，A 只报固定整数的保证分差最高为 −6。以 7/11 概率报零、4/11 概率报二，对任意 B 报价的期望分差至少 −10/11；B 的均衡策略可把它封顶在同一分数。输出保留精确分数与双方策略。该值描述重复对局的期望，单局可能得到矩阵中任一实际报价对应的分差。[复现局档](evidence/mixed-endgame.json) · [精确收益表与策略](evidence/equilibrium.json)

通信局的残局分析以本轮尚未登记任何承诺为前提。首个承诺一经登记，两席的 analyze 和 equilibrium 都会关闭，直至双方完成揭封并进入下一轮。此时仍可用 show 核对阶段与账本。
