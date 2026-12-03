# Pearl Circuit · 珍珠回路

一本可离线玩的 Masyu 谜题册。六道原创棋盘分为三级，从 5×5 的河口到 7×7 的防波堤。画一条横竖相连、没有交叉或分叉的闭环，经过所有珍珠，其余格心可以空着。

![Pearl Circuit 桌面实玩](evidence/final-desktop.png)

## 开始

在本目录运行 `python -m http.server 8000`，打开 [游戏](http://localhost:8000/)。浏览器普通静态托管也可直接提供这些文件。游戏使用原生 HTML、CSS、JavaScript，界面为英语，不需要账号、联网素材或构建工具。

- **白珠**处直行，在之前或之后的相邻格心至少转弯一次。**黑珠**处转直角，两个方向都须先直走过下一个格心。
- 点击相邻两点之间画线，再点擦除。切换 **Mark X** 将该边标为禁边。鼠标右键可直接标叉。标叉是笔记，判胜只检查真正画出的线。
- Tab 进入棋盘，方向键选择棋边，Enter 或空格使用当前工具，X 标叉。Undo / Redo 或 Ctrl/Cmd+Z、Ctrl/Cmd+Shift+Z 回退或恢复。
- 从 **Puzzle book** 或左右箭头切题，每题独立记录棋边、撤销与重做。**Reset puzzle** 有确认和撤销。浏览器本地存储允许时，刷新或重开可续玩。
- **Hint** 根据当前实线、禁边及邻格形状，指出一处可推理的珍珠或局部矛盾，并保持棋边原样。当已有小环无法触及其他棋边或珍珠，棋盘会标出该环的一点。
- 游戏直接判定珠规与连通性。完成后可以回看、重置重玩或换题。已通关记录保留。

## 关卡与验证

| 题名 | 难度 | 盘宽 | 珍珠数 | 完成的边数 |
| --- | --- | ---: | ---: | ---: |
| Estuary | Gentle | 5 | 6 | 16 |
| Salt meadow | Gentle | 5 | 5 | 18 |
| Ebb tide | Moderate | 6 | 10 | 30 |
| Moon pool | Moderate | 6 | 8 | 32 |
| Breakwater | Deep | 7 | 11 | 44 |
| Soundings | Deep | 7 | 12 | 44 |

题目及算法见 [关卡来源](docs/sources.md)。分级参考尺寸与约束搜索的分支量，未经玩家计时校准。

```sh
node scripts/verify.cjs
python scripts/play.py
```

第一条命令穷举每题的合法单环，检查多解、无解、相邻珠规、断路、分叉和子环反例。第二条需要 Python Playwright 与 /usr/bin/chromium，在临时本地端口真实操作桌面与触屏，截取游戏图片并检查恢复、赢局和页面错误。编写新题可运行 `node scripts/author.cjs`，原种子会重建题库。

[设计取舍与三份参照](docs/design.md) · [阶段证据](docs/stages.md) · [唯一性运行输出](evidence/uniqueness.json)
