# 设计、过程与证据

## 立项

面向喜欢单人顺序谜题的玩家。盘面颜色、文字、箭头、大小和编号让正背面及顺序都能被检查；同一份数学模型同时驱动出单难度、提示和回放。体验假设是可复查的最短线有助于理解一翻同时改变的两个变量。此判断来自经典题型和设计推断，本项目未开展用户访谈。验收包括从开档到收工、真实胜负及重试、第二张不同初态、回放与出餐凭据可独立验算、小屏可操作。与已有 pinbreak 的区别是每次原位反转整段前缀并翻面，没有删除棋子或分裂棋列。

## 视觉选择

| 方向 | 空间、材质与操作 | 取舍 |
|---|---|---|
| 夜窗餐馆传菜口（选用） | 横纹遮阳篷、瓷砖墙、沿盘边的深度按钮；订单像票夹小票 | 盘面与目标能并排对照，盘子就是操作面 |
| 热敏打印流水带 | 单栏黑白票根，每次翻转打印一行历史 | 过程可追溯，当前盘组在长记录里不够突出 |
| 俯视备餐台 | 同心圆盘、中心编号、环状切分指示 | 有空间感，盖住底盘后按层选择变困难 |
| 黑板战术谱 | 粉笔红绿箭头、横向变换轨迹、符号刻度 | 强于解释算法，手机横向轨迹压缩严重 |

系统使用暖白纸底、墨绿边框、砖红背面、奶油正面。Georgia / 系统中文衬线显示招牌；数字及按钮另由系统等宽与黑体处理。直接点击某层即可翻，悬停及键盘聚焦显示同一前缀。禁用动作、数字和方向文字保持可辨。减少动态效果沿用相同的静态状态。

## 参照与差距

2026-12-01 实际通过浏览器检索工具阅读以下公开页面，未运行或移植其程序。

| 原作与访问范围 | 具体比较、采用与余差 |
|---|---|
| [Labarre 与 Cibulka，Polynomial-time sortable stacks of burnt pancakes](https://arxiv.org/abs/1010.0219)，论文摘要 | 核对“逆序且翻面”的符号前缀语义。作者处理特定排列类的最优算法；本游戏用有限状态空间穷举换取任意小盘组精确答案。 |
| [Cibulka 的 Pancake sorting 研究程序与数据页](https://iuuk.mff.cuni.cz/~cibulka/pancakes/)，作者项目页 | 使用距离分层选订单，避免随意打乱后误判难度。研究工具对更大盘组采用更复杂界限，本作精确覆盖 3–6 盘，不能据此推断大规模性能。 |
| [Simon Tatham’s Portable Puzzle Collection 通用操作](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/common.html)，操作手册 | 参照重开、撤销、游戏标识与求解的分工，提供逐步可逆演示、持久进度与验算凭据。原作支持通用游戏描述与加载，我方 V1 凭据用于复核，单机存档自动恢复。 |
| [Codex Designer 原生分支](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native)，GitHub 文件 | 实际读取 SKILL.md、references/design-methodology.md、references/wish-toolkit.md。采用四种视觉概念、先操作再看截图的流程；未安装外部作图框架。文件 blob 前缀分别为 2ea30c99、3aa62398、37e82bf8。 |

## 阶段记录

| 阶段与目标 | 变化 | 检验 | 当时未决 |
|---|---|---|---|
| V0，小盘组是否能实时提供精确难度 | Python 元组图探针从目标遍历全部状态，检查计数 | [探针输出](evidence/v0.txt)，六盘覆盖 46,080 状态，最大最短距离 12 | 尚无可操作关卡 |
| V1，交付完整一晚的挑战 | 四位打包图、分层出单、七张主线及加单、操作面、保存、验单 JSON 与只读回放 | [Chromium 运行](evidence/browser.txt) 和 [全图独立算法对照](evidence/oracle.txt)；网页入口、下载实物及双端截图见 README | 屏幕盲审、独立交付审查与差距深化另行登记 |

V1 核心文件 SHA-256 为 `ddd4db7a46789b6f1da3650ec7492a2cf78bdbf22097790ea4144a0ecc05c53d`（engine.mjs）和 `7397a9f11e9770bec8da89111a4d813ef3d815ac944da084a8ff5a28f64a3b03`（game.mjs）。测试中的 Python 对照使用独立数据结构和邻居生成；这项算法交叉验证与外部人员审查分别记录。

## V2 至 V3

| 阶段与目标 | 变化 | 验证 | 剩余范围 |
|---|---|---|---|
| V2，小屏传菜口可读可点 | 根协调者前期盲看实拍，指出 390px 中文标题落单字、深度操作面过窄。手机字号改为随宽度调整，中英文标题各占完整一行。深度按钮扩为最少 44×44 CSS 像素，层行增加间距。 | [320px 六盘实际操作](evidence/mobile-320-rush.png)、[390px 六盘实际操作](evidence/mobile-390-rush.png)、[操作与测量](evidence/browser-v2.txt) | 浏览器触屏模拟，未在物理手机、所有系统字体验证 |
| V3，解释每一步对最短解的影响 | 新增“复盘我的操作”。逐翻查看实走前后、到终点的精确距离和多花的翻数；可从同一位置试选任意同优第一步，看所得盘组和最短续走；连翻同层的原路撤返单独指出。JSON 附完整诊断，标准库验单器独立重算。 | [操作截图](evidence/strategy-review.png)、[带绕路的真实凭据](evidence/detour-ticket.json)、[独立边枚举与篡改检验](evidence/strategy.txt)、[浏览器操作](evidence/browser-v3.txt) | 续走展示一条代表路径，只穷举并列最优的下一翻；不主张枚举所有完整最短路径 |

第 k 翻的额外代价为 1 + d(翻后) − d(翻前)，其中 d 是到目标的精确边数。一路相加得到“已花次数 + 剩余最短距离 − 开局最短距离”。因此最佳第一步并列时，每个分支都得到零额外代价，不会因为与系统默认回放不同而被判失误。第四单从初态翻 4 或 5 层都是最优；翻 5 后立即再翻 5 会回到原位，两翻总共消耗两次额外代价。复盘只读，试分支不会写进当前订单。

V3 的校验值保存在[原交付提交](https://github.com/juglanshutao-sudo/codex-random/blob/6fcc070ceef9e65e2fd1135613553c4125bf5d9c/flip-service--6e2fc8--p11/evidence/SHA256SUMS)，当前分支可用 `sha256sum -c evidence/SHA256SUMS` 核对。

## V4 两个标签的本机进度

工单 `dot-v4-atlas-p11-save-01`，r1，原批次 P11。基线为 `e94dca6e13e451c4b6dbdb9ddc6c999476ceb0f1`。同源两页从首单开始，A 翻 1、2、3 并接单，B 再翻 2，刷新后会退回首单的 [2]。同一单上，A 的 [1,2] 也会被 B 的 [4] 替代。[工单原文](https://github.com/juglanshutao-sudo/codex-random/blob/54e8b6319559ed9103d5ae2b9afefb58af5d36cc/orchestration/dot-v4-pilot-atlas-p11/save-01-r1.json)

翻盘、撤销、重做和接单共用一个同源 Web Lock。在锁内重新读取存档，逐字节比较玩家上次看到的版本；相符才执行操作，写入新的随机修订标识，然后更新盘面。即使两份操作记录恰好相同，修订标识也能区分撤销、重做等先后操作。浏览器的 storage 通知负责尽早提示，挂起或延迟的标签仍须通过锁内比较。恢复操作读取当时最新的盘面；切单或恢复前已经排队的旧输入失效。

保存沿用原来对订单号、翻盘层数、限额和终局的校验。没有新版键时才读取旧版 `flip-service.diner.v1`。首次成功操作写入 `flip-service.diner.v2`，旧值保留。打开页面或只看回放不会写入存档。当前页转为内存模式后不会再次尝试写入，重新载入可在权限恢复后续玩已保存的订单。凭据使用原格式，校验器和游戏引擎保持原版。

### 复验

在本项目目录执行。基线命令仅向临时目录提取 Git 对象。两条命令均使用真实 Chromium，每一对标签共用同一个浏览器上下文、HTTP 来源和存储。

```sh
baseline_dir=$(mktemp -d)
git -C "$(git rev-parse --show-toplevel)" archive e94dca6e13e451c4b6dbdb9ddc6c999476ceb0f1:flip-service--6e2fc8--p11 | tar -x -C "$baseline_dir"
python3 -B tests/checkpoints_browser.py --baseline --root "$baseline_dir"
python3 -B tests/checkpoints_browser.py
```

第一条浏览器测试以重现两次回退为成功条件。第二条验证新版的冲突提示、恢复、重新打开和存储降级；其中延迟通知、锁排队和读写失败是刻意构造的边界。单标签整班、撤销、回放、移动端及下载验票的命令见 [README](README.md)。[双标签实测输出](evidence/checkpoints-browser.txt) · [单标签与验票实测输出](evidence/checkpoints-regression.txt)

### 交给 Dot 前的独立复核

复核者 `/root/v4_review` 使用同源 Chromium 双标签，实测发现同一页点“接下一单”后、旧盘面仍可见时按数字键，会把排队的旧输入带进下一单。修正后再次持锁重复这个次序，订单 2 的记录为空；玩家在新盘面重新操作才计入。在另一条次序中，旧输入仍在等锁时先点“载入最新进度”，延迟回调得到锁后也保留新载入的 [1]。另让一页保持旧订单的复盘对话框，另一页接单，验证旧页试分支、关闭及按 U 均保留了新订单的存档。受验 `game.mjs` 的 SHA-256 为 `2919da67a55c4ddc0e1e1a46cbefc8e4effad59407630f98f1aedeb049dfe096`。

本轮使用 CPython 3.12.14、Playwright 1.62.0 和 Chromium 156.0.8078.79。相同来源和浏览器存储分区内的 V4 标签共用进度；不同设备、浏览器配置和各自隔离的隐私窗口不会互传。玩家看到盘面更新后，本次操作已经完成写入或收到页内模式提示；正在等锁时关闭页面可能放弃尚未显示的操作。Dot 的独立终审状态以工单回执为准。
