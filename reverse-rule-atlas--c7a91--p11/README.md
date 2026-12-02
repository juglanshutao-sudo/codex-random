# 逆生图谱 · Reverse Rule Atlas

把两行种子印成双色时空版画。在某一代翻转一格，留下原版和支线，再看这次改动怎样沿两个时间方向传播。默认印样 **Echo lattice** 来自三个等距脉冲与相邻双点，使用二阶规则 126。图上每一格都由当前种子推算。

![默认双色印样](evidence/echo-lattice.svg)

## 打开工作室

在项目目录运行以下命令并访问 <http://127.0.0.1:8000/>。运行时只读取同目录的静态文件，无构建步骤和外部资源。使用支持 Canvas、ES modules 和原生 dialog 的现代浏览器。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

1. 打开 **Edit cells**，按代号分别修改两条种子。每页八格，编号从 0 开始。右侧规则表从 **111 到 000**，亮格为 1，点击任一三格邻域便翻转它的输出。也可输入 0–255 的规则编号。
2. 用左右键按钮逐代移动，**Play** 向前连续生成，**Rewind** 向过去连续生成。**Origin** 回到当前版的种子时刻。每张图的顶部较早，底部较晚。第一种油墨用于种子锚点之前，第二种用于锚点及以后。
3. 点击图面或用聚焦图面的方向键选择探针。也可输入 **Probe generation** 与 **Cell**。按 **Fork at probe** 翻转探针处的一位。支线冻结该时刻原版的种子对和规则。**Compare with source** 可切换来源、支线、差异。差异图第一种墨显示由 1 变 0 的格，第二种显示由 0 变 1 的格。原版可在 **Collection** 中再次打开。
4. 在 **Collection** 添加另两套原创种子或换用其他环宽。**Print inks** 选双色印墨，**Print depth** 选 25、49 或 73 行。**Export print** 下载当前视图的矢量 SVG。
5. **Save atlas** 下载全部版、冻结来源及视图位置。**Save current pair** 下载当前代的最小状态。Frozen source 显示冻结的规则和双行种子，按钮 **Save source pair** 导出来源。在支线与差异视图，编辑器指向支线，**Save fork pair** 导出支线。差异本身可用 **Export print** 保存。刷新之前请保存文件。

**立即试用示例**：打开 [示范图谱](evidence/example-atlas.json)，它已将规则 150 的原版在第 −7 代第 36 格分支。切换到 Frozen source 读原版，再观察 [差异版画](evidence/fork-difference.svg)。单独打开 [该时刻状态对](evidence/endpoint.json)，可从相同的第 −7 代继续创作。

## 从孤立的末状态复原一张旧版

1. 用 **Open** 打开[第 +84 代的末状态](evidence/final/witness-endpoint.json)。这个文件仅有两行、规则、代号和格式信息。
2. 点击 **Recover earlier pair**，在 **Target generation** 输入 `-17`。工作室向后算 101 步，展示第 −18、−17 代的两行。点击 **Use recovered plate** 即可从这个位置另起一张可编辑的版。此操作也支持前向重建和同代读数。
3. 若要核对读数，先点 **Compare saved pair…** 选择[另行保存的第 −17 代检查点](evidence/final/witness-target.json)。其代号自动选为目标，两个 79 位的行均应吻合。**Save witness** 下载两份输入、重建行、步数和每行的差异下标。比较失败时也能保存证据；输入规则和环宽必须分别一致。
4. 在有 Node.js 的机器上执行以下命令可重算[该次检查](evidence/final/recovery-witness.json)。另给出的[单格差异样例](evidence/final/mismatch-witness.json)在前一行第 0 格与独立检查点相异。退出码 0 表示全部相同，1 表示有效记录内存在差异，2 表示输入无效或保存的结论与重算不同。

```sh
node verify.mjs evidence/final/recovery-witness.json
node verify.mjs evidence/final/witness-endpoint.json evidence/final/witness-target.json
node verify.mjs evidence/final/mismatch-witness.json
```

见[恢复工作台实拍](evidence/final/recovery-desktop.png)与[实际命令输出](evidence/final/cli-replay.json)。见证文件用于复算一致性，不能证明检查点出自哪位作者。

## 同一状态对怎样找回过去

以 `(P,C)` 表示第 `t−1,t` 两代。左右边界首尾相连，邻域编号为 `4L+2C+R`。设 `F(C)` 为规则位表对整行的作用，下一行满足 `N=P XOR F(C)`。所以从 `(C,N)` 仅凭同一规则就能构造 `(N XOR F(C),C)`。即使单行规则本身产生碰撞，成对状态仍可逆。打印会临时生成当前窗口的像素；播放、倒推和冷启动均调用两行更新。相同输入、规则、代号和印墨产生相同 SVG。浏览器会针对屏幕尺寸缩放和舍入像素，导出的矢量版有独立的纸张排版。

## 参照与创作选择

这是普通生成艺术项目。实际价值来自能编辑两个时间边界、保留一次干预前的来源，并带走可重建的版画配方。没有招募外部用户或测量市场需求。

| 参照 | 可对照的工作 | 本作的取舍与差距 |
|---|---|---|
| [Toffoli 与 Margolus，Cellular Automata Machines，第 14 章](https://people.csail.mit.edu/nhm/cam-book.pdf#page=153) | 二阶时间演化、状态成对与可逆性 | 明确实现环形一维二进制三邻域与 XOR 逆推。省去通用机器和高维动力学。 |
| [Wolfram Function Repository，ReversibleCellularAutomaton](https://resources.wolframcloud.com/FunctionRepository/resources/ReversibleCellularAutomaton/) | 规则号、连续两行初态、规则 30/90 等例子 | 可直接改逐位规则、保存状态并导出矢量图。内置示例使用有限环，不能直接替代不同边界条件的计算。 |
| [Fourmilab CelLab，TimeTun](https://www.fourmilab.ch/cellab/classic/manual/chap1.html) | 使用者可以亲手反转时间推进 | 向前与回卷分开操作，新增静止来源、不同时间切片的单点分支和差异印版。V3 可从末对跳回指定代，与另一份目标检查点逐位核对，在出错的行上标出列，并将该对生成独立印版。逐秒回放每个差异仍需手动操作。 |

本批按指定 Codex Designer 分支的 Wish 方法比较过四个方向：示波器加探针便于读位但画面偏仪表；活字铅版强调逐行出纸但遮蔽过去；多联底片便于比较却会缩小可操作的细格；最终采用中心有时间锚点的双向印样带。桌面将编辑器放在图版侧边，小屏按图版、播放、探针、编辑器顺序展开。设计方法源于[指定分支的 SKILL.md](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/SKILL.md) 及[设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/design-methodology.md)。该方法由批次前期阅读归纳，实际实现使用原生 HTML、CSS、JS、Canvas、Playwright 与 Chromium。

## 验证和复现

需要 Node.js 18+。浏览器工作流另需 Python、Playwright 和 Chromium；可用环境变量 `CHROMIUM` 提供可执行文件路径。浏览器测试通过 Playwright 将本地静态文件交给 Chromium，断言真实控件、下载、文件打开、触摸和键盘响应。

```sh
node tests/reverse.mjs
node tests/model.mjs
node tests/subjects.mjs
node tests/recovery.mjs
python tests/browser.py --out /tmp/atlas-replay
python tests/review_browser.py --out /tmp/atlas-replay
```

- [V0 试验计划](docs/V0-plan.md)与[逐宽汇总及独立进程输入输出](evidence/v0.json)。宽度 1–4 的 256 个规则共 87,040 个规则/状态对，每对检查前后与后前。另有 1,700 个独立已知解断言以及 5 次长距离独立进程恢复。
- [模型和负例检查](evidence/model.txt)、[最终 Chromium 工作流原始结果](evidence/final/browser.json)、[阶段记录](docs/stages.md)。
- [桌面实拍](evidence/final/desktop.png)、[手机宽度实拍](evidence/final/mobile.png)、[支线差异实拍](evidence/final/fork-desktop.png)。
- [独立交互审查](reviews/review_games.md)指出冻结来源保存了支线的规则与状态。V2 修复并执行[三视图真实下载/冷开复验](evidence/v2-browser.json)。V3 新增恢复与比对之后，在最终构建中再次[复验三视图、手机排版以及 HTTP 加载](evidence/final/v2-browser.json)。

## 边界与许可

每一份图谱最多 12 张版，原版预置环宽为 31、51、79、95、127，校验器接受 1–127 位的状态。中心代号和分支探针介于 −1024 到 +1024，印样可显示边缘以外的邻近代。只支持环形边界和二进制三邻域。状态显式保存到本地 JSON，不设云同步或后台自动保存。SVG 包含当前视图的可见行；如需重开使用 JSON。测试覆盖 Chromium 桌面与模拟触屏尺寸，未在实体手机和其他浏览器上验证。

本项目的代码、界面图形、三套种子、印版和图例均在项目内生成，采用 [MIT 许可](LICENSE)。外部书籍和软件仅作参考，权利属于原作者。项目没有分发第三方字体、代码或图片。

[最终独立复验与首轮问题记录](reviews/README.md)
