# 辫渡 · Braid Ferry

一款四股绳辫的限步改写游戏。选择一个交叉，在局部窗口应用合法关系，使航行中的辫词精确到达目标词。六个可独立进入的关卡涵盖正负交叉、远邻交换、隐藏抵消和需要临时加长的绕行。每次通关都能导出一份包含逐步状态的 JSON 证书。

## 游玩

从项目根目录运行，访问 http://127.0.0.1:8080/ 。仅使用本地静态文件，无打包、账号或在线依赖。界面为英文，以下是中文操作说明。

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

1. 阅读右侧的目标图和目标词。绳从左向右读取，字母 A–D 标识起始绳股；每段曲线上的完整实线从另一股上方越过。
2. 点图上的交叉或下方符号。虚线窗显示可用关系的位置。点击 **Braid slide**、**Distant swap** 或 **Cancel pair**。用 Tab、Enter 也可完整游玩。
3. 在 **Moves used** 达到预算前获得目标。**Hint** 搜索当前局面的剩余步数；**Undo** 可以从死路回退。**Route book** 可任意切换关卡，浏览器在同一来源保存各关进度和最佳证书。
4. **Replay moves** 回看每一步。通关后点击 **Export certificate**，页脚 **Verify a certificate** 会独立重演文件，拒绝非法移动、超预算、伪造中间帧、提前终局或错误目标。

### 示例航程

第一关选前三个交叉中任意一个，使用 Braid slide，把 1 2 1 改成 2 1 2。选择第四或第五个交叉执行 Cancel pair，删去 3 −3，即达到目标。也可先抵消再滑动。

第五关 Tidal Lock 的初始词 1 2 −1 没有普通局部移动。把负向逆对 −2 2 插入第零个空隙，得到 −2 **2 1 2** −1。滑动粗体三元组后相邻的 1 −1 可以消去，最后为 −2 1 2。可将 [示例证书](evidence/tidal-lock.json) 放入验证器复播，亦可用命令行验证。

```sh
node verify.mjs evidence/tidal-lock.json
```

## 规则与达成条件

用带符号整数写 σᵢ 和 σᵢ⁻¹。下标 i 表示第 i、i+1 条**当前通道**，不表示起始绳股。在正交叉中上方通道越过下方通道，负号反转上下关系。

| 改写 | 局部条件 |
| --- | --- |
| 三交叉滑动 | aba ↔ bab，a、b 同号且绝对值相邻 |
| 远邻交换 | ab ↔ ba，两生成元的绝对值之差至少为 2，符号任意 |
| 逆对抵消 | a(−a) → 空词，两个方向均适用 |
| 插入逆对 | 在任意空隙插入 a(−a)，仅第五关开放，字长上界为 5 |

| 航段 | 步数预算 | 最短步数 | 训练重点 |
| --- | ---: | ---: | --- |
| Switchback Strait | 4 | 2 | 滑动与抵消的次序 |
| Ebb Channel | 3 | 2 | 负号三元组 |
| Outer Banks | 3 | 2 | 交换后显露逆对 |
| The Narrows | 6 | 5 | 合并多次局部关系 |
| Tidal Lock | 4 | 3 | 先插入再消去 |
| Lantern Reach | 7 | 6 | 两个相邻的滑动窗口 |

每次记一步。有限状态图上 FIFO 广度优先搜索按步数递增扩展；所有关卡到达目标出队才记录最短路。提示的状态上限为 150,000，触顶时明确报告搜索上限。胜利只在当前词等于指定目标词时成立。端点排列相同可以掩盖不同的辫子，例如 σ₁² 与空词；数学上已等价也可能仍需改写数步才能停靠。

## 来源、需求与差异

- Emory/Oxford 的课程活动用辫子的图形运算说明同一对象的不同写法，提供了图形代数教学的公开使用场景。本项目增加有限步数闯关、可操作窗口和逐步证书。没有对市场规模或学习效果进行测量。[The Arithmetic of Braids](https://mathcenter.oxford.emory.edu/site/math108/braid_arithmetic/)
- SageMath 的 Braid groups 处理通用辫群元素及其运算。本项目聚焦四股有限词路径，验证某个具体可重演的走法。V0 使用独立实现的 Artin 自由群作用抽查语义，实际裁判逐步匹配局部规则。[SageMath Braid groups](https://doc.sagemath.org/html/en/reference/groups/sage/groups/braid.html)
- Dehornoy 的 Braid Applet 以研究演示呈现辫词图及变换。本游戏提供手工选择、有限预算、独立重放及精确终点，暂不具有该工具的广范围辫群算法。[Braid applet](https://dehornoy.lmno.cnrs.fr/Softwares/TressApp/AppletInfo.html)
- 已有项目「辫词档案」接收两段词，追踪自由群自同构并输出等价判定或不等见证。这里玩家逐步编辑当前词，控制步数、选取窗口并交付正向路径。独立自由群像仅用于开发测试，不生成游戏答案。

## 实现与复验

```sh
node tests/v0.mjs
node tests/campaign.mjs
node verify.mjs evidence/tidal-lock.json
python3 tests/browser.py
```

需要 Node.js 18+；浏览器测试另外需要 Python 3、Playwright Python 和 Chromium（默认 /usr/bin/chromium，可设置 CHROMIUM）。测试自动在回环网卡临时端口启动静态服务器。截图固定桌面 1440×900、小屏 390×844。游戏无需 Node 或 Python 浏览器库，以任何静态文件服务器发布即可。

| 内容 | 路径 |
| --- | --- |
| 规则、限步搜索及证书验证 | [engine.mjs](src/engine.mjs) |
| 原创关卡与图形生成 | [levels.mjs](src/levels.mjs) · [chart.mjs](src/chart.mjs) |
| V0 验证约定与穷举结果 | [约定](docs/V0-plan.md) · [汇总](evidence/v0-enumeration.json) · [逐词原始记录](evidence/v0-words.csv.gz) |
| 各关真最短路径与扩展数 | [搜索输出](evidence/campaign-search.json) |
| 浏览器端到端记录 | [操作结果](evidence/browser-results.json) · [桌面](evidence/desktop.png) · [小屏](evidence/mobile.png) · [证书复盘](evidence/replay.png) |
| 设计比较与阶段记录 | [设计与验收](STAGES.md) |

证书版本为 braid-ferry/1。level 选择已发布关卡，moves 中的 at 是从零起算的交叉位置，插入时表示空隙；gen 是插入对的首个有符号生成元；states 包含出发状态。导入最大 100 KB。在浏览器禁用本地存储时仍可游玩和导出。证书证明路径满足游戏规则，不能鉴别完成者或比赛用时。静态项目采用 MIT 许可证；代码、线路图、印章和六关编排均为本项目原创，参考页面仅作数学背景。[LICENSE](LICENSE)

## 自拟航段与可携带证书（V3）

在 **Route book → Design a practice passage** 输入出发词、目标词、步数预算、词长上界，并选择能否插入逆对。每次起航前用广度优先搜索求出这套规则下的最短步数。举例填写出发 `2 1 2 -1`、目标 `1 2`、词长 4：预算 1 无解；提高到 3，可先滑动最初三个交叉再抵消新出现的逆对，用 2 步到达。**Resume practice** 可恢复未完成航段。新设定会替换当前自拟航段，六个固定关卡各自保存。

支持四股、生成元 ±1 至 ±3、空词（输入 ∅）、词长上界 2–8、预算 1–7。返回「无路」仅说明给定局部规则与界限内未达目标；超过 12,000 个发现状态会单列「搜索中止」，不作可达性判定。自拟关卡导出 `braid-ferry/practice-1`，完整内嵌两端、步数、词长和插入权限，可在另一台机器重新检查。它证明写明的局部改写路径；不提供无界辫群判等，也不认证作者身份。固定关卡仍使用 `braid-ferry/1`。

```sh
node tests/practice.mjs
python3 tests/practice_oracle.py
node verify.mjs evidence/practice-proof.json
python3 tests/revision_browser.py
```

[自拟证书](evidence/practice-proof.json) · [独立 Python BFS 逐例结果](evidence/practice-oracle.json) · [修订版键盘与触屏操作](evidence/revision-browser.json) · [重叠动作预览](evidence/window-focus.png) · [插入前后定位](evidence/replay-diff.png) · [自拟航段编辑器](evidence/practice-studio.png) · [跨浏览器上下文复核](evidence/practice-verified.png) · [独立审查原文](reviews/review_systems.md)

[最终独立复验与首轮问题记录](reviews/README.md)
