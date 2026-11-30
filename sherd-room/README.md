# 合器 · The Sherd Room

一间可以带走的陶器修复室。先看完整器形，再把散落的陶片放回修复台。鹿角的一笔黑彩、莲瓣的一道刻线、鱼身的一排细鳞，都是寻找相邻断口的线索。

**[下载离线版 ZIP](https://github.com/juglanshutao-sudo/codex-random/raw/refs/heads/main/sherd-room/sherd-room.zip)** · 解压后用浏览器打开 `sherd-room.html`。图片、字体和游戏都已打包，可断网游玩。

![合器的器物档案。墨绿修复毡上陈列着赤陶双耳罐，下方的器物匣可切换至莲瓣瓶和游鱼罐。](./preview.webp)

## 三件修复习作

| 器物 | 陶片 | 拼合线索 |
| --- | ---: | --- |
| 逐鹿双耳罐 | 7 枚 | 环耳的弧度、鹿背和罐肩的回纹 |
| 青釉莲瓣瓶 | 9 枚 | 细颈的收束、双层莲瓣的交叠 |
| 钴蓝游鱼罐 | 12 枚 | 鱼鳞的疏密、水草和肩部的卷草 |

三件器物均为虚构，配图为本项目制作，尺寸为设计设定。

## 怎么玩

1. 在**器物匣**选择一件，点**观察纹样**可放大口沿、腹纹和圈足。
2. 点**开始修复**。器足已固定，拖动陶片，按 15° 步进旋转。断口位置和角度同时吻合时，陶片会扣合。
3. 小屏幕可以先**提示落点**，或用**辅助移至落点**把陶片移过去，再自行校准角度。
4. 拼好后可将带有接缝和器物细节的**修复图版保存为 PNG**。每件器物单独存档，可随时切换。

键盘操作需先聚焦拼合台。用 **N / P** 选片，**方向键**移动，**Shift + 方向键**微调，**Q / E** 旋转，**H** 提示落点，**Enter** 尝试拼合。

进度存于本机浏览器。使用隐私窗口、移动 HTML 文件或清理浏览器数据，可能会影响续玩。

## 从源码运行

直接用静态服务器打开本目录下的 `index.html`，例如在本目录运行 `python3 -m http.server 3000`，然后访问 `http://localhost:3000`。

```sh
python3 build.py
node --test tests/engine.test.cjs
python3 -m unittest discover -s tests
```

构建只需 Python 3 标准库。它会生成独立 HTML 和只含这份 HTML 的 ZIP。拼图采用确定性的 Voronoi 分区，每条断口由相邻陶片共用，再按器物透明度切出环耳、口沿和器足。画布负责选片与拖动，键盘与触屏调用同一套拼合逻辑。

界面设计参考了四向探索、焦点取舍和截图盲审的方法。[codex-designer](https://github.com/juglanshutao-sudo/codex-designer)

标题字使用 Noto Serif CJK SC 的本地子集。[字体许可](./assets/FONT-LICENSE.txt)
