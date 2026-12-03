# 遗词渡口

十二件渡口货物，六张名签，三代守渡人。每代先记住旧签、接四封口信找货，再给十二件货物命名。你可以留住最容易叫错的旧名，也可以留下足以让后人猜出新词的一套图案。末代开封时，大家把自己当时写下的取词根据连成家谱。

## 坐下来玩

适合语言兴趣小组、社团带领人与三至五位玩家。任选一个港口，单面打印一个十页包，准备笔和三个可封住的不透明纸袋。没有现成纸袋时可用随附归档带。两套使用不同图形、口信和词根，各自包含全套创港材料。完整规则写明等候安排、每代所见、出题、通航目标和重名计分。

- [桌游规则](rules.html)
- [苇湾 · 陶货与圆珠、横栓封口](print/reed.html)
- [雾屿 · 木箱与绳环、交结封口](print/mist.html)
- [一航实录及四列词谱](docs/example.md)

## 一个人试一航

下载本目录并打开 `index.html`，无需账号、构建或联网。也可在本目录执行 `python3 -m http.server 8120 --bind 127.0.0.1` 并访问 `http://127.0.0.1:8120/`。首页先给六签，收签后逐题按外观选货，确认前可撤回。锁定才揭出本次档号；目标和得分留到终局。完成三代可查看并排词谱、模拟来源、同题的三种得分、打印词谱或下载本局 JSON。急于看结果时可点“直接看本局模拟”。改变策略或种子后点击“重新开航”。同一浏览器标签页刷新会恢复本局，包括待确认选择與已经锁定的回执。禁用会话存储时仍可在当前页面完成。

模拟预设会完整记住六个图名配对。拼根按三项特征组词，散词给每件货独立命名，合称仅保留外形区分。三者使用同样的题目、继承货号与有限信息；同名时按可复现的种子抽选。真实纸局由下一位玩家决定规则，玩家可自由选任意六件，其选择对后代生效。纸上创港名录还包含两个不规则词。

## 交付与证据

| 用途 | 位置 |
| --- | --- |
| 作者、输入、对照、立项边界 | [简报](docs/brief.json) · [项目状态](project.json) |
| 版式取舍、阶段和限制 | [设计与验证](docs/development.md) |
| 可运行的规则和三种基线 | [游戏引擎](game.js) |
| 实际运行的抽样、计分和同题对照 | [原始结果](evidence/rules.json) |
| 纸包、口信及三代交互的结构自测 | [检查结果](evidence/materials.json) |
| 一次完整程序演示的输入、选择与结果 | [原始记录](evidence/demo.json) |

使用 Node 22+ 可执行 `node tests/selftest.cjs` 和 `node tests/materials.cjs`。启动本目录 HTTP 服务后，运行 `node scripts/browser-check.mjs http://127.0.0.1:8120/ evidence/browser` 可用本机 Chrome 生成真实截图、两套 PDF 和运行记录。用 `CHROME_BIN` 指向其他安装位置。

## 参照与原创材料

- 让人工语言在不同人之间迭代学习并观察结构变化。新作加入货物送达得分、继承选择及个人可带走的语言家谱。 [Kirby、Cornish、Smith 的迭代学习实验](https://www.research.ed.ac.uk/en/publications/cumulative-cultural-evolution-in-the-laboratory-an-experimental-a/)
- 随孤立社群的历史创造并失去词语。新作将有限继承张数与未见图案的实际识别绑定。 [Thorny Games《Dialect》](https://thornygames.com/products/dialect)
- 参与者在无声角色扮演中共同创造手语。新作在隔代传递的书面虚构名签上追踪哪些区分存活。 [Thorny Games《Sign》](https://thornygames.com/products/sign-a-game-about-being-understood)

本作的货物轮廓、纹饰、印签、虚构词根、规则和软件均为本项目原创，运行时只使用本机字体。实验目标是让参与者能指出哪些旧词被自己继承、哪些辨认因同音失手。这里的策略数据不能据以估计真实玩家或自然语言的演化。真人分代试玩、实物纸张遮光和剪卡辨识尚待实测。

项目 `heirloom-lexicon--aab35e--p10`，负责人 `/root/p10`，批次 `20261202-aab35e60dc`。

## 终局加玩与打印件

选一封已开封的口信，并排看真件和所选件，再试着收回一张旧签、教一件未见的货物。界面逐代重放同一批目标，显示两件货后来的名字和四封指认结果。雾屿、散词、种子 73 的可复现实例在[一航实录](docs/example.md)。

- [苇湾 A4 打印包](evidence/browser/reed.pdf) · [雾屿 A4 打印包](evidence/browser/mist.pdf)
- [手机口信与最后一件货](evidence/browser/mobile-last-cargo-with-order.png) · [终局换签对照](evidence/browser/desktop-swapped-inheritance.png)
- 运行 `node tests/workshop.cjs` 复现 2,592 次换签。详见[原始输出](evidence/workshop.json)与[Chromium 记录](evidence/browser/results.json)。
