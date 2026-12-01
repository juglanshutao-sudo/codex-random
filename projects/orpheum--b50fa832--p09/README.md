# 替场，开幕 · Understudy at the Orpheum

主演临场失声。你是奥菲姆剧场的舞台监督，要让替角黎禾和两名场务演完原创三幕短剧《末班渡船》。观众看到的可能是一位船夫终于向女儿认错，也可能只是他在岸灯下张了张嘴。

![第 01 场开演前，替角、椅子和灯都在左岸。右侧是当前提示和两位场务的指令。](evidence/desktop.webp)

## 开演

在现代浏览器打开本目录的 [index.html](index.html) 即可离线游玩。为了让浏览器稳定保留进度，也可在本目录用 Python 3 运行如下命令，然后打开 <http://127.0.0.1:8099/>。

```sh
python -m http.server 8099 --bind 127.0.0.1
```

游戏采用原生 HTML、CSS 与 JavaScript，图片已随附。桌面和手机都能游玩。Tab 选按钮，Enter 或空格执行，G 叫场，Esc 关对话框。每拍可慢慢想。届时暂停、关闭窗口，再从同一浏览器同一地址进入，会从刚才按下的指令接演。

## 一分钟上手

1. 默认第 01 场首拍「借火」需要替角在左岸，她已就位。先点 **温词 +1**，再点 **搬椅 →**。第二拍要用台词，第四拍需要椅子在台口。
2. 点 **GO 叫场执行**。上台的句子和漏项会写入日志。查看「待命提示」里的后三拍，决定谁提早走位，谁留下温词。
3. 阿乔每拍可以让替角走一站、温词或换角。阿岑每拍可以搬椅一站或打灯到任意站。人和椅不能在同一拍走同一路段。台词储备上限两份，叫场时按提示消耗。普通漏项影响准点成绩。
4. 每幕第六拍的 ◆ 是剧情揭示。丢掉第二次揭示即提前落幕。每幕仅能用一次 **即兴续拍**，会释放人员和路段，并让本句与下一句留下即兴痕迹。在叫场前可以反复 **撤回** 本拍指令。

「排练手册」有独立的一拍实操示范。正式演出的动作不会被练习覆盖。

## 再演和带走提示本

- 「场次与存档」提供六个明确编号。01、02、03 分别偏重预置道具、一人两角、双线并行。04、05、06 是各自的右岸开场镜像。每个编号有同一套可复演的要求。
- 随时下载 JSON 提示本。它携带版本、场号和已执行指令，包括尚未叫 GO 的半拍。任一份合法提示本均可载入，再从该处接演。浏览器存储被禁用时仍能手动下载。
- 日志记录每拍的台词、动作和缺项。「逐拍重放」根据动作重新执行每次 GO。它会展示当拍的人、椅、灯和存词。
- 想直接看成功结局，可从 [六套胜利行动序列](evidence/winning-scores.json) 中取出单个对象作为导入文件。例如在项目目录运行以下指令导出第三场的完整提示本。

```sh
node -e "console.log(JSON.stringify(require('./evidence/winning-scores.json')[2]))" > /tmp/orpheum-03.json
```

## 实测与复现

浏览器无需安装开发工具。验证使用 Node.js 24.22.3、Python 3、Playwright 1.62.0、Pillow 13.0.0 及系统 Chromium 156。前两项测试只用标准库。浏览器测试会在回环地址分配临时端口，独立运行，无需预先启动游戏服务器。

```sh
python tests/spike.py
node tests/game.cjs
# 重建验证用的六个行动序列
node tests/game.cjs --write-routes
# 验证依赖可安装在独立虚拟环境
python -m pip install playwright==1.62.0 Pillow==13.0.0
CHROMIUM=/usr/bin/chromium python tests/browser.py
# 可选，重新生成原创场景图
python assets/print_art.py
```

- [六拍原型](evidence/v0.txt)穷举可达局面，第一拍有八种起手能保住全部提示。只应付眼前需求的策略前五拍顺利，但第六拍同时缺椅位和一份词。
- [正式规则验证](evidence/engine.txt)从初始状态为全部六场找到六套不同的 18/18 行动，并重建全部记录。边界包括重复叫场、路段互斥、即时换角、即兴的当句与下一句、错版存档和非法操作。
- [浏览器试玩记录](evidence/browser.txt)包含第 03 场真实按钮走完十八拍的[全胜落幕](evidence/curtain-call.webp)，以及第 01 场只叫 GO 到第十二拍的[提前落幕](evidence/early-curtain.webp)。同一次测试完成排练、撤回、刷新恢复、逐拍回放、下载及坏档处理。另以 [390px 触屏](evidence/mobile.webp)完成首拍。
- [设计与迭代记录](evidence/design.md)记录四种界面选择及 V0 事前目标。当前未开展五名真人的可理解度访谈，亦未实测真人全剧耗时。六个场号均为作者编排的固定变体，实际剧场、人物和票证均属虚构。

## 参考与素材

- 在《Into the Breach》中，敌方行动提前公开。这里把可预读对象换成接下来三拍的人、灯、道具和台词要求。[Subset Games 游戏页](https://store.steampowered.com/app/590380/Into_the_Breach/)
- 《Overcooked!》通过不同工序共同交付订单。这里的两名场务争用时间和路段，让单人能把提出指令与看到舞台结果分开。[Team17 游戏页](https://www.team17.com/games/overcooked)
- 现实舞台管理用 standby 和 go 把技术提示落到具体台词、动作和时间点。这里把这个流程转译为公开待命提示和逐拍 GO。[UAF Stage Manager’s Handbook §8.5](https://www.uaf.edu/theatrefilm/stage-managers-handbook.php)

剧本、规则、角色、场景构图、纹理、角色和椅子的图像均由本项目原创。绘图源见 [print_art.py](assets/print_art.py)。参考作品的文本和素材未引入项目。字体由操作系统提供，优先使用 Noto CJK。原生 Codex Designer 的视觉方向与截图工作流用于设计核对，浏览器测试实际调用 Python Playwright。原创源代码、剧本及图片许可见 [LICENSE](LICENSE)。
