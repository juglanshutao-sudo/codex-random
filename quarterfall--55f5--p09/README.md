# Quarterfall

Quarterfall 是一款本地双人或人机重力四连棋。6 × 6 的棋盘坐标不动，每一次落子让重力顺时针旋转九十度。当前入边有六个带方向的编号，棋盘旁的罗盘预告下一次沉降。

## 开局

在本目录运行 `python -m http.server 8000`，打开 `http://localhost:8000`。无需安装前端依赖。点击通道、入边编号或按数字 1–6 落子。默认持红色 Ember 先手，对阵 Club 电脑。New match 可切换本机双人、后手或三种搜索深度。金色 Ochre 是十字纹棋，Ember 是圆环纹棋。

1. 棋子沿当前重力落至通道底部；四枚同色横、竖或斜线相连立即胜出。
2. 否则重力按 下 → 左 → 上 → 右 循环。每条线上所有棋子稳定压实，保持彼此先后顺序。任一方此时形成四连即可赢，所以自己落子可能让对手胜出。
3. 同时形成两色四连为和局；满盘且两色均无四连也为和局。

## 回放与挑战

实时棋局在本浏览器恢复，最近 12 个不同的终局保存在 Replay shelf。打开 Review 或导入简码，前后逐手复盘。示例 `QF1-363126333313633` 是一局 15 手的终局，第 15 手重力转向后 Ember 获胜。回退到第 14 手，点 Challenge this position 可持下一手颜色挑战电脑。完整简码记录从空盘开始的双方输入，浏览器会重演并拒绝非法通道、已满通道和终局后的多余落子。保存关闭或存储空间不足时可手动复制简码；不会向远程发送记录。

## 实际参考与差距

于 2026-12-01 阅读以下作品和规则。玩法窗口、转向规则及控件均为本项目独立实现。

| 参考 | 观察 | 本作与其距离 |
| --- | --- | --- |
| [Pascal Pons 的 Connect 4 Solver](https://connect4.gamesolver.org/) | 可逐列显示完全搜索的胜负分数，切换人工/电脑并回退步数。 | 本作有旋转和双方终局判定；三档 AI 只搜索 1、2 或 4 层，不保证完美对局。 |
| [Pentago 规则与示范局](https://www.ultraboardgames.com/pentago/game-rules.php) | 放置可即时获胜；旋转后双方同时成线可和局，示例逐步展示转向。 | 本作重力固定转向，整盘棋子滑落，玩家不能选择要旋转的象限；没有立体棋具。 |
| [2048 原作的游戏管理器](https://github.com/gabrielecirulli/2048/blob/master/js/game_manager.js) | 沿移动方向选择遍历次序，保存 tile 原位置并在移动后写入本地状态。 | 本作保留唯一编号与两阶段位移；没有合成和随机补块，因此对局可用纯操作序列重建。 |

## 复现与归属

- `node tests/spike.mjs` 验证四向稳定沉降与手算棋例。
- `node tests/engine.mjs` 验证单赢、双赢、满通道、纯函数、完整电脑对局、非法回放与战术选择。
- `python tests/browser.py` 真实操作两个 Chromium 上下文并记录桌面、手机、终局截图。需 Python Playwright 和可执行 Chromium，非默认位置可指定 CHROMIUM。服务仅监听 127.0.0.1 随机端口。
- 设计比较见 [设计记录](docs/design.md)，各阶段检查见 [阶段记录](docs/stages.md)。批次 20261201-55f5acddbf，负责人 P09。
- 全部代码、CSS 棋盘、SVG 罗盘、图标和棋子为项目原创，采用 [MIT 许可](LICENSE)。字体由系统提供，无第三方图片、字库或音频。设计流程参考 [Codex Designer](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)。
