# 合队之线 · Gather Lines

两人轮流移动棋子，先让全部同色棋子连成一队的人获胜。每一着的步幅等于出发点所在整条横线、竖线或斜线上的棋子总数。点一枚棋子，逐方向预读步幅，再点合法落点。

## 打开棋桌

用现代浏览器打开本目录的 index.html。在限制打开本地文件的浏览器中，在此目录运行：

```sh
python -m http.server 8000 --bind 127.0.0.1
```

浏览器访问 http://127.0.0.1:8000/ 。页面只用 HTML、CSS 和 JavaScript，无须安装游戏依赖，启动后可以断网操作。可从「对手」选电脑或同机双人。切换局面或「重开本局」会开新局；要保留旧局先导出棋谱。电脑执朱砂，用确定性的两层走法搜索、连通组数和棋子分散程度选步。

## 体验与校验

1. 标准开局先选 b8，再点「南 2」，整条 b 线的 b1、b8 决定了两格步幅。点 b6 落子，电脑回应。
2. 切换「孤子陷阱」，从 e4 吃 c4。朱砂最后两子 g7、g8 相邻，即使轮到玄青吃子也判朱砂胜。「同时成团」中 f2 吃 c2 后双方都连通，本桌依据第二版规则判玄青胜。
3. 用「上一手」回到落子前，或勾选「标记分组」辨认同色连通块。「隔岸相连」则可试 e3-c3。棋盘支持方向键和回车。
4. 导出 JSON 棋谱。读入时逐手按原开局重验，错误文件保留当前对局。读入后以同机模式继续。examples/ 中的三个残局结果和 full-game.json（由电脑从标准开局自弈至第 32 手朱砂胜）均可直接读入。

棋谱最小格式如下。setup 可取 classic、bridge、gift、double、defense。moves 中每项为出发格、连字符和目标格；无着时使用 pass。导入上限为 100,000 字节与 2,000 手。

```json
{"format":"gather-lines/1","setup":"bridge","moves":["e3-c3"]}
```

## 在实盘或复盘中推演两手

在「局面」选「三着解围」，点棋谱旁的「两手推演」。从 28 种合法着中选 **e1-f2**，朱砂有 29 种应手，其中 **a5-d5** 能立即取胜。点「应手后」在棋盘上核对收束后的队形，再切换到 **d5-g8** 观察朱砂的胜着数降为零。共有三种防法：d5-a2、d5-g8、e6-f5。棋盘以细框标出出发格，粗框标出落点。点「原局」可重新比较。

候选着和应手都列出完整的合法清单。标签区分当手获胜、直接送胜、和棋、对手有一步胜着和暂时守住。推演服从当前棋谱前缀的三次重复和强制过手规则；在「上一手」的历史局面同样可用，关闭时恢复原棋谱。搜索只看到对方下一手。读入 examples/defense.json 可复演上述漏防结果。「三着解围」取自本机完整自弈棋谱第 28 手后的局面，作为教学开局时重新计算重复次数。

## 复现

```sh
python -B proof.py
python -B verify.py
python -B browser_check.py
python -B study_verify.py
python -B study_browser.py
python -B mobile_readline.py
```

第二条需 Node.js，独立枚举 90 个局面双方着法和连通块。browser_check.py、study_browser.py 和 mobile_readline.py 为浏览器验证，需要 Python Playwright、/usr/bin/chromium 和本地回环端口权限。默认截图写入 evidence/，设 GATHER_SHOTS 可改为临时目录。截图是 1280×920 与 390×844 视窗上真实操作后的画面；移动版保存全页。

实际参照、四种设计方向与范围见 [DESIGN.md](DESIGN.md)。[迭代记录](evidence/versions.md)、[内核验证](evidence/v1-engine.txt)、[界面验证](evidence/v1-ui.txt)、[桌面](evidence/v1-desktop.png) 和 [触屏](evidence/v1-mobile.png) 均可独立查看。

## 作品与边界

游戏规则归功于 Claude Soucie；公开资料链接列在 DESIGN.md。本作棋局、程序、文本、界面和截图为本批独立制作；页面使用系统字体，不附第三方游戏素材或代码。两方同时连通采用行棋方胜。无步自动过手，同一局面且同一方行棋第三次出现即和。棋谱以五种受支持的开局为起点，不支持任意摆盘和联网对战。

### V2 矮屏读线和键盘入口

手机选方向后，当出发格、落点与读线说明能同屏容纳时，棋桌将三者一并带入视口。四种开局均从本方棋子进入键盘操作。375×667 复验中，b8、b6、说明分别出现在 y=10–49、88–127、425–447。见[截图](evidence/v2-mobile.png)和[独立初审](reviews/p10-v1.md)。

V3 的[独立算法对照](evidence/v3-strategy.txt)核对了教学残局的 855 个应手，另附[桌面推演](evidence/v3-desktop.png)、[375×667 触屏推演](evidence/v3-mobile.png)、[实盘与历史操作日志](evidence/v3-ui.txt)及[矮屏读线与键盘复测](evidence/v3-readline.txt)。
