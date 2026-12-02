# Twist Domino

一场能离线玩的双轨多米诺选牌对决。你与电脑对手 Spindle 共用三包牌，各自铺成一条六节的莫比乌斯环带。前五节要考虑下一轮会留下什么接口，第六节还要把终点上轨接到起点下轨。

![实际桌面对局，第二包选牌中](docs/desktop.png)

## 开始一局

用现代浏览器打开 `index.html`。也可在项目目录运行以下命令，再访问终端显示的本地地址。运行本体只有原生 HTML、CSS 和 JavaScript，全套图形在本地绘制。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

- 牌左侧上下两格是入口，右侧是出口。点一张牌，在 **Junction** 面板对照自己的开放端与该牌入口。单轨相等得 1 分，同时相等得 3 分。
- **Reverse** 免费交换两端。**Swap lanes** 同时调换上下轨，每名玩家每局能用两次。预览可撤回，只有按 **Place ribbon** 落子才消耗次数。
- 每包四张，双方各拿两张，再打开下一包。每一张都能打，接口失配只影响分数。上方 **You / Spindle** 可查看另一人的环与牌数。
- 第六张除普通接口得分外，还检查其出口与起点的反序值。只接回一轨得 2 分，两轨全接回得 6 分。总分较高者赢，同分平局。
- 例如起点上/下为 1/2，末手出口 2/1 可取得全部 6 分。若同一张的入口双轨也命中，该手共得 9 分。

### 种子、续玩与回放

**New match** 接收 1–48 个字符的种子。相同种子生成相同牌和起点。游戏每手自动保存，使用同一浏览器和地址打开会回到当前局。**Replay** 可从头逐手查看棋盘和比分，**Return to match** 返回实际进度。**New match → Export current replay** 可导出未完局，终局也有导出按钮。用 **Open a replay** 选择导出的 JSON，可复盘或接着未完成的牌局。文件只保存版本、种子与动作，导入时重新执行规则校验。

## 机制与实现

`engine.js` 是无界面的确定性规则引擎，`board.js` 将半扭带参数曲面投影为 SVG，用实际的已放牌值绘制带面。起点、空位、待落位置用不同底色和分段轮廓区分。手牌和接头检查面板另有点数或数字。

对手在当前可见牌包内做双方交替的极大极小搜索，使用 α–β 剪枝并合并等价方向。估值是双方分差与剩余换轨机会的加权差。搜索会考虑把高分牌留给对手的代价。规划视野止于当包末尾；未来牌包的内容与下一包的随机期望均不进入估值。

## 复现和验证

```sh
node tests/engine.cjs
python tests/browser.py --screenshots docs
```

规则验证使用 Node.js 18+ 内置测试包。浏览器检查需要 Python 3.10+、Playwright 和 Chromium，可通过 `python -m pip install playwright` 及 `python -m playwright install chromium` 准备。也可用 `CHROMIUM=/path/to/chromium` 指定系统浏览器。脚本只启动回环 HTTP 服务器，在 Chromium 中执行实际按钮操作。

规则测试覆盖末手交叉反例、方向、换轨耗尽、非法回放、20 个种子的完整双 AI 对局和隐藏牌包隔离。浏览器脚本走完一次人机对局，验证键盘、读取进度、终局、前后逐步回放、文件往返与重新打开。截图来自第二包实际选牌。小屏为 390 × 844 视口，截图包含完整页面。[查看小屏](docs/mobile.png) · [设计取舍与 V0 目标](docs/design.md)

## 对照作品

| 参考 | 实际查看到的规则 | 借鉴与落地差异 |
| --- | --- | --- |
| [Block Dominoes，Pagat](https://www.pagat.com/domino/line/block.html) | 玩家轮流让牌接在牌列一端，手中无牌可接时跳过。 | 保留端点决策。这里每端有两条轨，部分匹配计分，接口失配也可出牌。 |
| [Azul，Next Move 英文规则，第 3 页](https://cdn.svc.asmodee.net/production-nextmove/uploads/sites/4/2024/06/EN-Azul-Rules-Next-Move-web.pdf#page=3) | 玩家从一个展示盘拿走一种颜色的全部牌，余牌移入中央区。 | 公开选择会改变对手可拿的内容。本作三次亮出四张，逐张选取，方向和出口影响分差。 |
| [Trax，Maastricht University 的 Ludii 条目](https://ludii.games/details.php?keyword=Trax) | 相邻轨必须按色连接，目标包括完成己方颜色的闭环，规则含强制续放。 | 固定长度的独立半扭环把闭合转化为可算的交叉接口。竞争发生在共享牌包，每个接口也能单独得分。 |

资料核对日期为 2026-12-01。产品图形、图标、版面、算法与代码均为本项目原创，未使用参考作品美术、品牌素材或第三方运行时包。源码与截图按 [MIT 许可证](LICENSE) 提供。浏览器字体依赖系统回退。

### Packet study and keyboard turns

Place a ribbon with Enter and the next draft restores keyboard focus to the first playable ribbon after Spindle finishes. Moving focus elsewhere during the opponent's turn keeps your chosen position. The junction panel shows the crossed target throughout the match. **Study this packet** computes a best-play continuation for both sides until the current packet empties. The search never reads the undealt packets. Open it during replay to compare your historical choice with a line from that position. The complete Chromium match checks this preview, keyboard handoff, saved state and replay export/import.

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P09-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
