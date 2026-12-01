# Lantern Parity · 灯阵星图

用三张逐格编排的目标星图练习奇偶翻转，再根据种子挑战一张自由图。点按一盏灯，它及其上下左右邻灯会一起反转。让灯阵和目标中每个位置都一致，便可进入下一章。

![低空信标的灯阵与目标星图](evidence/desktop.png)

## 开始

在本目录运行以下命令，打开 <http://127.0.0.1:8000/>。游戏只读取目录内的静态资源，界面语言为英文。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

- Target chart 中的星标对应亮灯，圆圈对应灭灯。坐标按字母列、数字行排列。
- 使用鼠标或触屏按灯。键盘 Tab 进入灯阵，方向键移动，空格或 Enter 操作。Reveal a hint 给出当前状态的一步最短解并将焦点移到对应灯。
- 依次通关 Low Beacon、Twin Spires 和 Northern Crown，最短分别为 2、4、8 步。重复点灯会相互抵消，但会计入步数。Reset 重新开始当前图，保留最好成绩。
- Chart atlas 可切换章节，或输入 0 至 999999 的种子。同一种子与重置会再现相同目标和初态。三个章节与最近一次种子图的进度保存在当前浏览器同源的本地存储中。选择另一个种子会替换上一张种子图。

## 看懂一条解法

点击 Reveal a hint 后，选择 **Rehearse the shortest route**。在演练中用 Next step 和 Previous 逐帧查看同一组开关的效果，点击任一小灯可查出哪几步改变了它。奇数次翻转会反转原状态，偶数次会保留原状态，每盏灯都能这样核对。Return to puzzle 回到刚才的实战局面。进入第二章的初始局面，可对比同一目标的 16 组可行按键集合中选出的 4 步路线。

![第二章演练中选择 B2，查看经过该灯的开关](evidence/rehearsal.png)

## 解法与验证

将每个开关影响的灯写成一个二进制列。目标与当前灯阵异或得到所需变化量。程序用 GF(2) 行消元检验可达性，枚举自由变量比较所有可行按键组的汉明重量，选择最短的一组并提示其中一格。种子初态由目标应用一组合法开关生成。该实现的位掩码限于本作提供的 2×2 到 5×5 测试与玩法。

```sh
node tests/engine.mjs
node tests/restore.mjs
EVIDENCE=/tmp/lantern-evidence python tests/browser.py
```

前两条需 Node.js。浏览器验收需 Python Playwright 与 Chromium，可通过 CHROMIUM 指定可执行文件。对照测试枚举小盘的全部按键组合，采用独立的距离计算更新灯阵。程序绘制灯具、夜空与山体刻线，无外部字体或资产。[设计与三项参照](docs/design.md) · [模型证据](evidence/v0.txt) · [浏览器记录](evidence/v3-browser.txt) · [窄屏](evidence/mobile.png) · [完成画面](evidence/solved.png)

[迭代、独立评审与验证记录](docs/verification.md) · [V3 数学与存档验证](evidence/v3-model.txt)
