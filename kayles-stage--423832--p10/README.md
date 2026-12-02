# Kayles Stage

熄灭最后一盏灯的人赢。灯熄灭后，插座留在原位。一手落在灯列中央，原本的一列就变成了两个独立的小局。六幕游戏可单人挑战精确求解的电脑，也可两人轮流操作。界面使用英文。

![Kayles Stage 的第一幕，三排舞台灯与操作单](evidence/v3-desktop.png)

## 开始游戏

在本目录运行 `python3 -m http.server 8010 --bind 127.0.0.1`，然后访问 [本机入口](http://127.0.0.1:8010/)。运行时只读取同目录的四个静态文件，无远程 API、第三方脚本、字体或素材请求。浏览器须支持原生 dialog 与现代 JavaScript。

1. 点一盏亮灯，可以再点同排紧邻的一盏。按 **Dim light** 或 **Dim pair** 提交。相隔空座、位于不同灯排的两盏灯不能合为一手。
2. **Playing with** 可切换电脑或同屏双人。玩家在单人模式取得最后一盏灯，便会在此设备点亮该幕完成标记。六幕均可自由选择。
3. **Request a hint** 先给出灯段；继续点选才展示数值和具体落子。键盘用 Tab 或左右键移动到灯泡，用回车或空格选择，Tab 到 Dim 后确认。Escape 清除灯泡选择或关闭对话框。
4. **Replay & files** 按手数回看、导出、导入。回退之前会列明丢弃的手数，并允许取消或先导出完整线路。每次落子保存在浏览器当前源的本地存储；导出文件保存一幕的模式与完整走法。

## 两分钟复盘演示

从 Replay & files → Import cue file 导入 [第一幕的两手记录](demo/missed-cue.json)。选择 **Find first missed win**。玩家熄灭 B2–B3，让总值从 5 变成 2；如果改熄 B1，电脑下一手面对的总值就是 0。分别点 **Play out the recorded cue** 和 **Play out the alternative**，将 Reply 滑块拖到终点，两条线路给出相反的赢家。复盘不会写入真实走法。另有 [第六幕完整胜局](demo/curtain-call.json)。

[查看实际复盘画面](evidence/v3-cue-analysis.png) · [查看手机双灯选择](evidence/v3-mobile-pair.png) · [查看六幕完成结局](evidence/v3-curtain-call.png)

## 规则实现

设 `G(0) = 0`。对长度为 n 的连续灯段，枚举取一盏或两盏，使左右分别余 L、R 盏。以所有 `G(L) XOR G(R)` 的最小未出现非负整数为 `G(n)`。全场值为每一段的值进行异或的结果。总值非零，当前方可以留给对手零；总值为零，面对完美对手没有强制胜法。在败势中，电脑选第一手合法着以确保复现。每步最多涉及一个灯段。所有剩余组合均由分段计算得到。

`engine.js` 负责合法着、分段求值、应手、演算变化与文件校验。导入文件只接受六幕内的合法起局与逐手可重放的坐标；单人局中若电脑有制胜着，还会验证其应手价值。导入错误保留原局。六幕是原创编排，Kayles 规则与 Sprague–Grundy 理论均为已有成果。

## 验证与资料

| 命令 | 在本次运行中检验的内容 |
|---|---|
| `node tests/engine.cjs` | 独立整盘递归 oracle 比对 8,192 个局面及 70,656 手。六幕共 150 个开局合法选择全部走到终点，128 个失机均有正确替代着。 |
| `python3 -B tests/play.py v3` | 用 Chromium 操作网页并打赢六幕，验证双人回合、360px 触摸、键盘双选、持久化、导入导出、回退确认和两个复盘结局。 |
| `python3 -B tests/capture.py v3` | 在 1280×800 和 390×844 下采集真实页面及手机选中状态。 |

浏览器测试需安装 Python Playwright，`/usr/bin/chromium` 可执行，并允许回环连接。已测试 Linux Chromium，移动端为触摸模拟。未在实体移动设备、Safari 或 Firefox 上验收。直接双击文件的路径受到本次 Chromium 企业策略限制；以上本地 HTTP 启动方式经过实际操作验证。项目无在线匹配，单一活动线路通过 JSON 分别保存。本作品未进行真实用户研究。

[设计取舍与三个参照](docs/design.md) · [V0–V3 迭代记录](ITERATIONS.md) · [独立评审与复验](REVIEW.md) · [算法输出](evidence/v3-oracle.txt) · [浏览器输出](evidence/v3-play.txt)

负责人为 P10，批次号为 20261201-423832b170。代码、游戏画面与灯具图形为本项目原创。运行时依赖浏览器提供的系统字体与标准 API。
