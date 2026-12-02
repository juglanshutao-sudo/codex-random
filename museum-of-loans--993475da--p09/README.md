# Museum of Loans · 借展博物馆

一个人、六个展位、十二次开幕。每月从有限的借展市场选一幅作品，在归还之前让它和邻作一起得分。全年目标为 200 声望。每幅展画都是本项目原创的数字版画。

![六月的一次布展预演](evidence/v3/in-play.png)

## 试玩

在本目录运行 `python -m http.server 8000`，然后打开 [游戏入口](http://localhost:8000/index.html)。无需构建、登录或在线素材。页面为英文，规则入口为 **How to play**。

1. 在 **Loan desk** 选一件作品。卡片列出家族、每月声望和归还月份。
2. 点展墙上的空位，或覆盖旧展品并支付 2 点提前归还费。预演会显示声望明细。也可点 **Keep current hang** 保持原展。
3. 点 **Open exhibition** 结算本月。横向、纵向相邻的同家族作品每对加 3 点。前三季的主题依次奖励 Flora、Form、Place，每件加 2 点。最后三个月每月集齐三个家族加 6 点。
4. 先计分，再返还本月到期作品。12 月结束后归还所有余件。**Loan register** 可按月回看当时的展墙、分项得分和逐件归还记录。

每月最多调入一件，每个展期持续 2、3、5、6 或 8 个月。年末跨年合同在闭馆时提前结束，不收费用。Edition 支持 0–999999，同一编号和决策序列逐月复原相同结果。报价会跳过已挂作品。相同月份因前序不同决策而持有不同作品时，报价也可能变化。

浏览器将种子、已确认决策和当前预演保存在本地。结束后重开仍保留完整终局。重玩或更换编号前有二次确认，会覆盖本机这季的记录。键盘可用 Tab、Enter、Space 选牌和挂画，Escape 关闭手册或登记簿。在窄屏上点选借品会回到展墙，预演和开幕按钮紧接在展墙下方。

## 比较两种布展

点好展位后，**Compare with keeping the wall** 会列出本次调入与保持原墙在当月及后续最多两个月的逐月得分、分差和归还明细。两条路线都按合约到期归还，此后不再调入新作品。十二月截断预测。关闭对照即可继续更换方案，只有开幕才写入本月登记。

可在编号 0 复现一个取舍。一月维持原展；二月选 Earthen Bowl 放在 A1，替换 Evening Estuary。换画的二月收益少 2 点，但跨过三月底的归还与四月主题切换后，三个月累计得到 13 点，原展得到 11 点。[对照画面](evidence/v3/comparison.png)

## 可复现的演示与测试

- [完整七组对照](evidence/strategies.json) 含逐月决策和得分。编号 7 的即时得分策略获 235 分、无提前归还，考虑占期的策略获 248 分、两次提前归还。编号 6203 同为 244 分。这是启发式比较，未求全局最优。
- [首次桌面画面](evidence/v3/desktop.png)、[窄屏画面](evidence/v3/mobile.png)、[终局](evidence/v3/ending.png) 均由本项目实际 Chromium 运行生成。
- [功能与设计记录](docs/development.md) 记录参考作品、布局探索和验证边界。

```bash
node tests/rules.js
node tests/strategies.js > evidence/strategies.json
node tests/forecast.js > evidence/v3/forecast.json
python tests/browser.py > evidence/v3/browser.json
```

浏览器脚本使用 Python Playwright、系统 Chromium（默认路径 /usr/bin/chromium）和临时回环 HTTP 服务。前两项验证仅需 Node.js。测试会真实操作 12 次开幕、读档、逐月回看、重玩、新编号和触屏挂画。

## 文件与素材

`game.js` 负责报价、评分、归还与重放。`app.js` 负责展墙与本地寄存。`assets/make_prints.py` 用 Pillow、NumPy 与固定随机种子绘制十二幅不同的虚构版画，自带 webp 文件可直接离线显示。画作、排版、图标和程序在本项目中原创，无外部字体、图片或运行库请求。所列博物馆、游戏仅用于机制与展示比较。

## 独立终验与交付

本批验收所用代码为 `8f6e009fb`。各项复核均保留原始发现及修正后的结论。[独立评审](reviews/README.md) · [批次报告](../_lab/batches/20261201-993475da/report.md)
