# Quarterfall

<!-- batch-55f5-release -->
**V3 已验收。** 独立对照 320 局的 4,046 个棋位；可实际重放双赢和局、落子获胜和沉降获胜。[已复验源码 1c661cd](https://github.com/juglanshutao-sudo/codex-random/tree/1c661cd0651b110e8402ecc27e0525726c007726/quarterfall--55f5--p09) · [visualqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P09-visualqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

Quarterfall 是一款本地双人或人机重力四连棋。6 × 6 的棋盘坐标不动，每一次落子让重力顺时针旋转九十度。当前入边有六个带方向的编号，棋盘旁的罗盘预告下一次沉降。

## 开局

在本目录运行 `python -m http.server 8000`，打开 `http://localhost:8000`。无需安装前端依赖。点击通道、入边编号或按数字 1–6 落子。默认持红色 Ember 先手，对阵 Club 电脑。New match 可切换本机双人、后手或三种搜索深度。金色 Ochre 是十字纹棋，Ember 是圆环纹棋。

1. 棋子沿当前重力落至通道底部；四枚同色横、竖或斜线相连立即胜出。
2. 否则重力按 下 → 左 → 上 → 右 循环。每条线上所有棋子稳定压实，保持彼此先后顺序。任一方此时形成四连即可赢，所以自己落子可能让对手胜出。
3. 同时形成两色四连为和局；满盘且两色均无四连也为和局。

## 回放与挑战

实时棋局在本浏览器恢复，最近 12 个不同的终局保存在 Replay shelf。打开 Review 或导入简码，前后逐手复盘。示例 `QF1-363126333313633` 是一局 15 手的终局，第 15 手重力转向后 Ember 获胜。回退到第 14 手，点 Challenge this position 可持下一手颜色挑战电脑。完整简码记录从空盘开始的双方输入，浏览器会重演并拒绝非法通道、已满通道和终局后的多余落子。保存关闭或存储空间不足时可手动复制简码；不会向远程发送记录。

## 两阶段战术研究

点 **Study a move** 可以在真实棋局、回放当步或三个训练局面上比较六条通道。左盘显示刚落下的位置，右盘显示旋转、沉降后的每一枚棋子。虚线标出新棋，实线标出四连。旁边会说明着陆坐标、移动枚数、胜负阶段，以及对手下一手有哪些立即获胜的通道。第一阶段已经成线时会跳过旋转。只要没有点下执行按钮，预演不会消耗回合或改变实时存档。

| 练习 | 起始码 | 可验证决策 |
| --- | --- | --- |
| Win on the turn | `QF1-6163514152` | Ember 选择 2 号，转向后获胜。 |
| An opponent’s line | `QF1-34162625261` | Ochre 走 1 号会直接帮 Ember 连四；走 2 号给 Ember 下一手获胜机会。 |
| Two lines at once | `QF1-42535262515243` | 3 号在落子阶段立即取胜；4 号在同一转向让两色各自成线，和局。 |

训练素材是用固定伪随机种子 1909 枚举本作合法对局后筛选的原创前缀，答案由生产规则重演并经测试检验。练习属于公开题库。预演只穷举下一手的立即胜势，深层强制胜负仍需自行判断。

## 实际参考与差距

于 2026-12-01 阅读以下作品和规则。玩法窗口、转向规则及控件均为本项目独立实现。

| 参考 | 观察 | 本作与其距离 |
| --- | --- | --- |
| [Pascal Pons 的 Connect 4 Solver](https://connect4.gamesolver.org/) | 可逐列显示完全搜索的胜负分数，切换人工/电脑并回退步数。 | V3 可比较六条通道的两阶段走向与对方立即制胜回复；三档 AI 只搜索 1、2 或 4 层，不保证完美对局。 |
| [Pentago 规则与示范局](https://www.ultraboardgames.com/pentago/game-rules.php) | 放置可即时获胜；旋转后双方同时成线可和局，示例逐步展示转向。 | 本作重力固定转向，整盘棋子滑落，玩家不能选择要旋转的象限；没有立体棋具。 |
| [2048 原作的游戏管理器](https://github.com/gabrielecirulli/2048/blob/master/js/game_manager.js) | 沿移动方向选择遍历次序，保存 tile 原位置并在移动后写入本地状态。 | 本作保留唯一编号与两阶段位移；没有合成和随机补块，因此对局可用纯操作序列重建。 |

## 复现与归属

- `node tests/spike.mjs` 验证四向稳定沉降与手算棋例。
- `node tests/engine.mjs` 验证单赢、双赢、满通道、纯函数、完整电脑对局、非法回放与战术选择。
- `node tests/study.mjs` 检测 3 道训练题的 18 个合法决策、4 个具体结论、所有下一手立即胜着，以及分析前后的 AI 行动一致性。
- `python tests/keyboard.py` 检测按钮焦点下的数字快捷键、弹窗标题、回合后通道焦点以及输入框保护。
- `python tests/browser.py` 真实操作两个 Chromium 上下文并记录桌面、手机、终局截图。需 Python Playwright 和可执行 Chromium，非默认位置可指定 CHROMIUM。服务仅监听 127.0.0.1 随机端口。
- 设计比较见 [设计记录](docs/design.md)，各阶段检查见 [阶段记录](docs/stages.md)。批次 20261201-55f5acddbf，负责人 P09。
- 全部代码、CSS 棋盘、SVG 罗盘、图标和棋子为项目原创，采用 [MIT 许可](LICENSE)。字体由系统提供，无第三方图片、字库或音频。设计流程参考 [Codex Designer](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)。
