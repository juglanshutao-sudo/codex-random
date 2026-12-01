# Button Escrow · 纽扣寄售桌

一盘七批次、最多十三步的双人公开信息策略游戏。你可以拿走钮扣并支付本批货的费用，也可以花一枚稀缺黄铜钮让给电脑。相同的一批货，珊瑚钮在你手里值 2 分，在对手手里值 0 分；蓝钮刚好相反。珍珠与黄铜对双方都值 1 分。哪怕收益为负，抓住便宜的一批也可能让对手接下更贵的下一批。

## 开始

在本目录运行以下命令，然后打开浏览器中的本地地址。客户端为原生 HTML/CSS/JavaScript，游戏本身没有安装依赖。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

访问 `http://127.0.0.1:8000/`。入口为 [index.html](index.html)。英文界面桌面和手机均可用。首局是固定的 №1921，结算后可选择同局再试或随机新局。

1. 每人有三枚储备黄铜钮。过牌时将一枚储备与本批次指定的一枚额外钮加入共享池，对手行动。储备耗尽必须拿取。
2. 拿取时结算**己方价值总和减去该批固定费用**，因此分数可以为负。对手开下一批。剩余储备没有终局分值。
3. 七批分完后总分高者获胜，同分为平局。打开 Lot manifest 可查看全部七批的初始货、费用、加码色，人与电脑可见信息相同。
4. 游戏将种子和动作记录保存在此浏览器本地。刷新会恢复到行动者，包括电脑的待执行回合。打不开的存档会重置并提示。Move history 下的 Review moves 可逐步复盘并返回当前局，结算页也可直接复盘。每个已走回合都显示两种选择的即时得分，以及双方此后均最佳应对时行动者的终局分差。

**试一局。** №1921 首批各有一枚珊瑚、蓝与珍珠，费用 4。立即拿取净得 −1 分。过牌会再加入黄铜、珍珠并让对手选择。全部步骤都可重开并核对。[实际浏览器操作记录](evidence/v3-browser.json) · [桌面](evidence/desktop.png) · [手机](evidence/mobile.png) · [结算](evidence/settlement.png) · [决策复盘](evidence/review.png)

## 选择与对照

桌游玩家需要能直接计算结果的过牌博弈。V0 的 256 局早期货单中双方总是拿取。在最终固定货单上只关掉批次费用，过牌出现 285 次，强制拿取零次。启用费用后，过牌增加至 935 次，产生 129 次无储备强制拿取。公开未来货单使玩家可以判断交出主动权的代价；电脑使用完整极小极大搜索，平值时拿取。先手优势随货单而变。256 个编号是设计探测，不能证明真实人类玩家体验或总体公平。

| 游戏参照 | 核对的机制 | 本项目采用的不同处理，以及仍有的差距 |
| --- | --- | --- |
| No Thanks! | 花筹码拒绝，后来者可以连同累积筹码拿牌 | 这里双方对颜色估值不同，过牌增加两个物件且有固定结算费。缺少多人读心与隐蔽筹码。 [AMIGO 规则](https://blog.amigo-spiele.de/content/ap/rule/02455-GB-AmigoRule.pdf) |
| Jaipur | 公开市场、双人时机判断、不同种商品兑现；大批出售可获得奖励 | 这里的库存和未来批次都公开，每步只做一项二选一。没有持手交换和分批销售。 [Space Cowboys](https://www.spacecowboys-games.com/game/jaipur/) |
| Schotten Totten | 双方通过局部较量取得石界，各区域形成不同机会成本 | 本作让下一批的先手位置参与当前价值判断。游戏串行结算，没有同时争夺九处位置的空间组合。 [IELLO 规则](https://iellogames.com/wp-content/uploads/2016/08/schottentotten_rulebook_EN_light.pdf) |

## 复现

```sh
node tests/engine.test.js
node tests/probe.js
node tests/probe.js --initial
node tests/probe.js --no-fees
python3 tests/browser.py
```

前两项只需 Node；浏览器检验额外使用 Python Playwright 与 Chromium（可设 CHROMIUM_PATH）。检验脚本自动启用仅监听本机的临时 HTTP 端口，并将桌面、小屏、结算截图写入 evidence。已测 Node 24.22.3、Python 3.12.14、Chromium。暂无真实触屏硬件可用，小屏证据来自 Chromium 的触控仿真。[设计取舍](DESIGN.md) · [迭代与检验](STAGES.md) · [V0 结果](evidence/v0.json)

实现与素材均由项目负责人 /root/p10 为本仓库原创。游戏参考资料保留原作者权利，仅用于机制对照；未复制其图文、商标或代码。运行时无第三方库、远程素材或数据服务。

## 交付核对

已复验版本 `0256b618465d`。可在本目录运行 `python3 -m http.server 8000 --bind 127.0.0.1`。[最终独立复验](../_lab/batches/20261201-fen-781d/reviews/P10-final.md) · [批次记录](../_lab/batches/20261201-fen-781d/report.md)
