# Isotope Urn · 密封样本柜

一款可离线运行的推断游戏。三只密封罐各装 12 粒矿物。你选择滤镜扫描尚未观察过的颗粒，将读数与三份候选配方对照，再决定是否动用全战役仅有的三次精密鉴定。每关可以提前提交，判断错误也能继续走完整个战役。

![三次扫描后，证据行显示滤镜、矿物结果和可用的鉴定操作](evidence/final/desktop-play.png)

## 开始游戏

在本目录运行下面的命令，再打开 [本机游戏](http://127.0.0.1:8000/)。游戏只加载本目录中的 HTML、JavaScript、CSS 与 SVG，服务器只监听本机。没有安装包、账号或后端依赖。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

现代浏览器也可尝试直接打开 [index.html](index.html)。本次验收环境禁止浏览器访问 file URL，实际验收使用上述本机 HTTP 入口。存档按浏览器与站点来源保存，继续战役时请使用相同端口。

1. 选择 **Amber lens** 或 **Pearl lens**，点击 **Scan next grain**。命中会辨认出该矿物，未命中则留下两种可能。每粒只扫描一次。
2. 在 **Reading log** 中对任意尚有两种可能的读数点击 **Assay (1)**，把它收窄至唯一矿物。三次鉴定由整个战役共用。
3. **Candidate profiles** 显示每份配方中的 Amber、Azure、Pearl 数量与观察后的概率。展开 **Compare next scans** 可查看两种滤镜下一次命中的概率，以及预期减少多少不确定性。
4. 至少扫描一粒后，选择一个候选，点击 **File identification** 并确认。答对得到 160 分，减去本关每扫描一次 4 分、每鉴定一次 15 分。答错得 0 分。三关至少答对两关即通关。

**Campaign** 菜单可开启新的种子战役、导出 JSON 或逐步重放。种子由 1 至 32 位 ASCII 字母、数字、连字符或下划线组成。默认种子为 PELAGIC-07。随附的 [演示记录](demo/campaign.json) 可通过 **Open record for playback** 打开，按 **Step** 前进、**Back** 回退。36 步演示使用三个鉴定名额，以两关正确、226 分通关。演示包含一次合理策略下的失败。[手机视口布局截图](evidence/final/mobile-play.png) · [滤镜预测截图](evidence/final/desktop-forecast.png)

## 概率如何计算

每关的三个配方等先验。一次普通观察对应一个矿物集合。命中时集合大小为 1，未命中为 2，鉴定把以前的集合替换成大小为 1 的集合。对于给定配方，算法在“还剩哪些颗粒”的状态之间递推。若某状态还有 n 粒、其中某种有 k 粒，兼容的该种转移以 k/n 加权。对所有兼容序列求和得到似然，再对三个配方归一化。因而追溯鉴定不会把同一粒算成第二次抽样。界面百分比四舍五入，极小的非零概率显示为“小于 1%”。

滤镜预测对“命中”和“未命中”两条分支分别计算后验，使用当前熵减去分支期望熵得到以 bit 为单位的信息增益。预测只读取已公开的证据，不查看封存的答案或排列。均匀先验描述游戏中的配方，不对应真实地质材料。

## 复现

规则和界面使用浏览器内置功能。算法检查需要 Node.js 18+ 和 Python 3.10+。本次实测 Node.js 24.22.3、Python 3.12.14。浏览器脚本使用已安装的 Python Playwright 1.62.0 与 Chromium 156.0.8078.79，默认可执行文件为 /usr/bin/chromium。图像为响应式 Chromium 视口截图，手机尺寸 390 × 844，桌面 1400 × 970。手机证据使用触屏仿真。

```sh
python3 tests/probe.py
node tests/engine.test.js
node tests/policy.js
node demo/build.js
python3 tests/capture.py final
python3 tests/campaign.py
python3 tests/offline.py
sha256sum -c evidence/final.sha256
```

375 组小牌库穷举、六项规则回归、完整游戏操作、重开恢复、JSON 往返及可逆重放均有记录。用固定的 96 个种子比较两种只使用公开数据的策略，相同的 0.85 提交阈值、鉴定策略和计分下，按信息增益选镜相较轮流选镜，正确数从 237/288 提高到 253/288，总抽样数从 2650 降到 2214。该比较仅描述这批种子与策略。[原始统计](evidence/policy.jsonl) · [规则测试](evidence/final-tests.txt) · [完整浏览器流程](evidence/final-campaign.txt)

## 实现与范围

- [规则引擎](engine.js) 包含种子、牌库、似然、信息增益、预算和事件校验。[交互层](app.js) 负责操作、同源存档和只读重放。已落地的游戏事件进入记录，尚未扫描时的滤镜切换和未提交的选择属于临时界面状态。
- 三个固定关卡有独立配方、种子派生的封存答案与牌序。单机面向自愿解谜，玩家通过浏览器开发工具可以看到生成规则。分数没有联网排行榜。
- 瓶体和纸面排版均为项目原创，图案由 [Python 绘图脚本](docs/draw_vial.py) 生成。SVG 已随项目包含；游玩无需 Python 绘图。使用系统字体，无外部字体或素材服务。
- 实际读取了 Codex Designer 原生 SKILL、设计收敛、工艺及 Wish 参考资料，采用四个方向比较和截图盲审。三项外部参考、版本证据和独立评审分别见 [设计资料](docs/design.md)、[迭代记录](docs/iterations.md) 及 [同行复核](../_lab/batches/20261201-5abd1a/reviews/p10-product.md)。
