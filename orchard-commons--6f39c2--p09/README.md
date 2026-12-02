# 四畦果园 · Orchard Commons

为每口水井分出四格相连的土地，每区恰好要有一棵授粉树。四张地图分别有 3、4、5、6 口井。一块地改划给隔壁的井，有时会切断原区。

![野蜂岭的完整分畦图](evidence/completed.png)

## 开始一局

在本目录运行以下命令，再打开 <http://127.0.0.1:8000/>。游戏采用原生 HTML、CSS 和 JavaScript，无需编译、账户或外部素材服务。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

1. 在地图或分畦簿中选一口井。初始选中 A。
2. 点一格空地，将它划入当前井区。点其他井区的地块可转移归属，再点自己的地块可移出。井本身固定。
3. 分畦簿显示每区的格数、树数和连通情况。相邻指共用一条边。允许临时断开或超额，便于重分。
4. 所有井区达标后进入下一张图，也可用图册切换关卡。重划本图可撤销。当前浏览器的同一站点会保存四张地图和上次打开的位置。

Tab 可进入棋盘，方向键选格，回车或空格落笔，数字 1–6 换井，Ctrl / ⌘ + Z 撤销。撤销历史仅保留本次会话的最近 160 步。浏览器禁止持久存储时仍可完成当前会话。

## 关卡与判定

初始数据在 `levels.js`，每张图只含尺寸、水井和授粉树位置。运行时 `engine.js` 从每口井沿共边地块做广度优先搜索，用实际玩家分区判断胜负。随作品保留的 `oracle.py` 用另一种方法构造并穷举整图覆盖，验证地图唯一解。游戏不需要加载 Python 或答案文件。

| 图 | 尺寸 | 井数 | 随机候选取到第几个 | 证明唯一的搜索节点数 |
| --- | --- | ---: | ---: | ---: |
| 晨光圃 | 4 × 3 | 3 | 2 | 4 |
| 青梨坡 | 4 × 4 | 4 | 54 | 11 |
| 白榆湾 | 5 × 4 | 5 | 4 | 22 |
| 野蜂岭 | 6 × 4 | 6 | 144 | 48 |

搜索节点数反映此求解器的工作量。实际玩家的难度与完成时间尚未做用户试验。浏览器提供局部诊断，不能保证一个尚未填满且无告警的局面还可完成。

## 复验

下列命令在 Python 3.12.14、Node.js 24.22.3 下运行。最后一条需要 Python Playwright 与 Chromium，我们使用 Playwright 1.62.0、Chromium 156.0.8078.79。验收脚本只在本地启动临时 HTTP 服务。

```sh
python3 oracle.py --seed 816
python3 -m unittest -v
python3 verify_browser.py --screens
```

四项单元测试核验固定种子的关卡、完整覆盖唯一性、零解 / 多解反例、独立浏览器引擎判胜、损坏存档和行边界。浏览器脚本在桌面和触屏模拟器都完整解四张图，并操作重划、撤销、关卡切换、刷新恢复和损坏存档回退。320 像素视口另检验六列棋盘的格宽及横向溢出。

实际证据见 [初始桌面](evidence/desktop.png)、[触屏中局](evidence/mobile.png)、[桌面通关](evidence/completed.png) 和 [逐关枚举结果，含剧透](evidence/core-probe.json)。过程与边界见 [迭代记录](ITERATION.md)。

## 来源及原作说明

2026-12-01 查阅三款分区作品，作为机制与交互比较。此处的需求假设是纸笔谜题玩家愿意试探修改边界并观察两侧的变化，未开展玩家访谈。

- Districtr 的操作手册将地图笔刷与分区选择配合使用。我们保留选区再着色，采用固定水井、等面积和授粉树作为纸笔谜题条件。[Districtr User Guide](https://legacy.districtr.org/guide)
- Peggy Weil 的项目介绍说明 The Redistricting Game 先在二维地图重划，随后模拟制度流程。本作在单张地图内即时计算每个井区的结果。[The Redistricting Game](https://pweilstudio.com/project/redistricting-game/)
- Mapmaker 允许多方竞相重画边界。这里使用单人完整覆盖和唯一解，让分区过程可还原并核验。[Mapmaker 玩法](https://en.boardgamearena.com/gamepanel?game=mapmaker)

游戏、源代码、地图、井与花图标、果树林刻线插图和截屏均为本次原作。参考页只用于研究，未复制其图像或代码。字体使用设备上已有的中文衬线与无衬线字体。采用 Codex Designer 指定分支的四个视觉方向比较、先验证风险和真机浏览器截图方法。[Codex Designer](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native)

**检查可解性** 会保留当前盘面，搜索能覆盖全图的划法。若当前分区排除了所有解，它会指出可单独验证的冲突格。不同标签切关各自保存选图，单关进度在标签之间同步。可运行 `node test_engine.js` 和 `python3 verify_browser.py` 复验。
