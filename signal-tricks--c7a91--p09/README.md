# 信号墩 · Signal Tricks

一人跟花纸牌游戏兼逻辑制题器。海岸站公开未来每一墩的引牌，你决定何时赢、何时输。制题时，选择一条合法走法并删除线索，试着用最少的线索唯一确定整条赢输谱。三个固定站点分别提供 5、6、7 墩残局。界面使用英语，以下给出中文操作说明。

## 开始游戏

需要现代浏览器与本地静态文件服务器。进入本项目目录后运行下列命令，打开 <http://127.0.0.1:8090/>。无包安装、账号、网络素材或后端。ES 模块需要 HTTP 服务。

```sh
python -m http.server 8090 --bind 127.0.0.1
```

1. 从 **Play** 开始。**Signal contract** 按顺序列出所有引牌。Win 要赢，Lose 要输，Open 接受任一结果。Flare 为光芒，Tide 为潮水，Reed 为芦苇。三类花色同时有图形与文字。
2. 有同花就必须跟花。同花且点数较大则赢，其余情况输。点击手牌或按当前手牌位置 1–7 出牌。Tab 和 Enter 可使用其他控件。Undo 取回上一张，Restart 重开该局。Station 菜单可换局。
3. 在 **Compose** 点 **Play a new target**，打完自由手牌以登记自己的赢家谱。也可从站点目标开始，或在解完一局后点 **Compose this route**。
4. 点击编号线索切换 Kept / Open。查看剩余赢家谱数与全局最少线索数。**Replay desk** 播放替代赢家谱。当只剩目标时，点 **Remove 01 → …** 一类的按钮即可看去掉该关键线索的具体反例。**Next trick** 逐次回放并同步纸票。
5. **File contract** 检验唯一性并记住当前目标最少用过几条线索。每个站点与目标分别计分。刷新能续接本地进度。存储被禁用时仍可在当前页游玩。

6. 唯一谱确定后点 **Share ticket** 复制短码。另一位玩家在自己的游戏副本点 **Open ticket** 粘贴即可开局。短码只含固定站点、保留线索及开放位。发送方还可以另行下载含解答的 JSON 证书。

## 交换一张自制任务票

在 North Head 的自由制题模式打出 Flare 1、Tide 9、Tide 2、Reed 8、Flare 8，保留第 2、5 墩。游戏生成短码 `ST1-NORTH-.W..W`。收件人仅看到两次必须赢的提示，可独立尝试解局。该局在刷新后继续，切回普通 North Head 时恢复原先的站点手牌。收到另一个短码会替换当前接收局。不同码只使用固定的三套公开牌面，无需账号或服务器交换数据。

[实测发送画面](evidence/share.png) · [手机接收局](evidence/received-mobile.png) · [浏览器下载的答案证书](evidence/sample-answer.json)

证书会公开完整目标和一手解法，并逐条列出去掉保留线索后有几个其他赢家谱、其中一手如何出牌。冗余线索的其他谱数为零。使用 `node verify.mjs evidence/sample-answer.json` 可独立重算牌局、全局最少数、去线索替代数，逐张验合法性和结果。它验证数学内容，未提供身份认证或数字签名。调换为同一赢家谱的另一条合法手序也能通过。

## 一次完整电报

在 North Head 依次出 Flare 8、Tide 2、Tide 9、Flare 1、Reed 8，结果为 **WLWLL**。制题时仅保留第 1 墩胜、第 2 墩负，6 条可达赢家谱缩为 1 条。删去第 1 条线索后，Flare 1、Tide 2、Tide 9、Flare 8、Reed 8 可以打出 **LLWLL**。两组手牌在第 2 墩同为负，故原来的第 1 条不可再删。证据来自实际浏览器的 [操作记录](evidence/browser.json)、[桌面](evidence/desktop.png)、[手机](evidence/mobile.png)、[制题器](evidence/composer.png)及[逐墩反例](evidence/witness.png)。

## 求解与验证

浏览器深度优先展开合法前缀，按完整赢家谱分组，对每组保存一条见证手序和等效手序数。对 n 墩的每个目标，遍历全部 2ⁿ 个线索子集，比较仍相容的不同赢家谱。唯一且大小最小的所有子集都是最优解。删掉其中任一线索后，可从相容集合取出另一条赢家谱的合法见证。上限为 7 墩，最坏检查 5040 个完整出牌排列和每个目标 128 个掩码。判定“已完成”时，官方契约本身已经验证成唯一谱。

独立校验器生成原手牌的全排列，逐位置判断跟花，再与前缀算法比对；它也独立按位置集合检查每一组掩码。共查对 26 个赢家谱、2432 组目标与掩码，逐个核对所有最优解的关键线索反例。Cape Farrow 存在 4 条线索删一即失去唯一性，而全局仅需 3 条，实际检验了极小与最小的区别。

```sh
node tests/search.mjs                       # 使用种子 73091 重新发现三个样本
node tests/v0.mjs > /tmp/signal-v0.json
diff /tmp/signal-v0.json evidence/v0-enumeration.json
node tests/records.mjs
node tests/exchange.mjs                      # 复核所有 3,159 种 W/L/开放 码
node verify.mjs evidence/sample-answer.json
python tests/browser.py                     # 需 Playwright 与 Chromium，重新生成截图与流程记录
python art/draw.py                          # 可选，Pillow 重新生成原创插画
```

浏览器测试使用本机 Chromium（可用 CHROMIUM 环境变量指定可执行文件）与临时 loopback 端口。完整[逐谱、掩码与见证数据](evidence/v0-enumeration.json)和[阶段记录](docs/stages.md)可复核。

## 参照、用途与边界

| 参照 | 采用的设计经验及本作差异 |
| --- | --- |
| [The Crew: Mission Deep Sea 规则](https://www.thamesandkosmos.co.uk/wp-content/uploads/2021/02/691869_Crew_Deep-Sea_Manual.pdf) | 公共任务和跟花让后续每次出牌有意义。本站将任务改为固定引牌与逐位可删的逻辑契约。受实体任务可转交的启发，V3 让玩家交换只公开保留线索的任务票。 |
| [For Northwood! 出版方介绍](https://sideroomgames.com/product/for-northwood/) | 单人精确取墩给玩家制定计划的空间。本作需区分具体每一墩的赢输，且可自选目标再验证线索。 |
| [The Fox in the Forest Duet](https://renegadegamestudios.com/fox-in-the-forest-duet/) | 将牌桌决策连接到可见的局外进度。本作以契约队列标出将至引牌和已打结果。 |

这些出版物提供公开可观察的相邻玩法，不能估算本作市场需求或玩家留存。本站重点是小局面可验证的制题活动。三关均为选定的确定性小局，短码可手动传给另一位玩家；尚未提供随机长牌局、公开服务器目录或实时多玩家协作。手机测试使用 Chromium 的触摸模拟。

## 评审与复验

[独立评审](reviews/review_games.md)通过 Git 快照启动了 V1，并在阅读代码前检查截图。V2 修复保留线索号对比度、指南图标和 favicon。桌面和手机的保留号前景对背景对比度均达 9.18:1。[视觉及网络复验](evidence/visual-retest.json)

V3 用独立全排列结果对照全部 3,159 种公开提示。516 种可唯一解码，654 种有多解，1,989 种无解。所有唯一票据均可往返，验证器检查了 2,352 个线索删除结果、5 种篡改和 6 种坏格式。Chromium 在两个独立浏览器数据环境中走通跨会话复制、接收、刷新继续、解出自定义票和回到原局。[穷举结果](evidence/exchange-exhaustive.json) · [端到端验证](evidence/browser.json)

## 实现与授权

原生 HTML、CSS、JavaScript 模块，运行时无第三方库。规则文本、三种花色图形、站点、海岛电台插画及渲染脚本均随本项目提供，采用 [MIT](LICENSE)。系统字体由浏览器提供。上述商业作品仅作比较。方案形成时使用 Codex Designer 指定分支的方法、Wish 可证伪试验、Python / Pillow、Node.js、Chromium 和 Playwright，工具不作为产品代码分发。

[最终独立复验与首轮问题记录](reviews/README.md)
