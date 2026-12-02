# Cantilever Club · 港湾悬挑俱乐部

单人回合制堆叠游戏。港口已经搭好三层基础梁。你从三个公开货位挑选一根梁，把配重调到左侧或右侧，指定相对下层中心的偏移，争取让一根站稳的梁越过合同标线。老接缝也会随着这一手改变受力。

![North Quay 桌面实机画面](evidence/desktop.png)

## 开始游戏

在本目录运行下列命令，然后用浏览器打开 http://127.0.0.1:18111 。游戏使用本地 HTML、CSS、JS 和原创矢量场景，运行无需下载或联网。

```sh
python3 -m http.server 18111 --bind 127.0.0.1
```

1. 在 **Field guide** 内翻完四页，或直接选梁。卡片分别标注长度与质量。深色套环是整根梁的质心。
2. **Offset** 每档 2 cm，相对当前顶梁的几何中心。**Ballast** 翻转梁内配重。虚线框是落点，先看 **Support check**，再按 **Lower beam**。
3. 标线从码头右边缘量起，任一稳定梁的最右端达到标线就赢。倾覆和用完吊次都是结局。每厘米最佳稳定距离计一分，赢时另外加上十倍的「剩余吊次 + 1」。同合同、同种子的胜局最高分存在本机。
4. **Contracts** 可选 3 个码头与可选的整数种子（0–999999）；种子影响逐手补货。三个默认种子均有实证通关路线。自订种子没有全局可解保证。
5. 运行、草稿位置与配重会自动保存。**Lift log → Replay lifts** 可逐帧前进和后退，**Save replay file** 下载 JSON。在 **Contracts → Open a saved replay** 导入；退出历史重放会回到原来的对局。

接缝按钮 QUAY / J1 / J2 等会在图上标出对应接触面和合质心。**Stack reach** 是整个假想堆叠的最右端。向内缩时，刚选的梁可能完全位于码头上，而原有梁仍在码头外。

键盘 1–3 选梁、← → 移位、F 翻转、在页面背景按空格落梁。聚焦按钮后可按 Enter 或空格。支承/日志标签可用方向键切换。小屏可直接点按。桌面、移动及倾覆截图分别见 [desktop](evidence/desktop.png)、[mobile](evidence/mobile.png)、[tipped](evidence/tipped.png)。

### 一局实例

North Quay 默认种子 117。第一手 Girder、+16 cm、配重左，梁端到 30 cm。第二手 Lattice、+4 cm、配重左，稳定到 38 cm，78 分。直接在第二手加大偏移可能让更低的接缝越界。[可导入的两手棋谱](evidence/north-quay.json)

### 一道下层先翻的实战题

进入 **Field guide** 第三页，选择 **Study a failed joint**。第二手的顶梁质心正好落在 J4 右边界，最上层仍满足静力条件。J3 以上合重 11 kg、合矩 140 kg·cm，右界为 12 cm，右边缘力矩余量为 11×12−140 = −8 kg·cm。负号说明下层先翻。

点 **Compare opposite ballast**，保留同一架梁、位置和历史，仅把这一手的配重翻面。现在所有接缝都稳定，最紧处在码头，余量约 4.84 cm。此功能适用任一棋谱的任一已放梁。**Restore recorded ballast** 回到实际记录。对局和高分都保持原来进度。**Lift log → Export force table** 可保存原局全部接缝逐手载荷、质心、左右缘矩、接触范围、成败与得分。对照时导出的仍是原始记录。[关键局面图](evidence/joint-study.png) · [原局棋谱](evidence/joint-study.json) · [九行力表](evidence/joint-forces.csv)

第三关的可导入棋谱先安两梁，再向内回收 10 cm 后外伸 20 cm；第四手稳定到 54 cm。[East Breakwater 棋谱](evidence/east-breakwater.json)

## 核验

```sh
node tests/engine.cjs
python3 tests/browser.py
```

核心测试只需 Node 18+。浏览器测试另需 Python 3.10+、Playwright Python 和 Chromium；例如运行 `python3 -m pip install playwright` 并安装本机 Chromium，或 `python3 -m playwright install chromium`。可用环境变量 `CHROMIUM_PATH` 指定可执行文件。测试自己打开临时的 loopback 服务和两个独立浏览器上下文。运行 `python3 tests/browser.py --screenshots` 重制四张实机截图。测试覆盖矩、边界、三关胜利路线、失败与预算用尽、无效操作、保存、输入与逐帧重放。见[设计与检验协议](docs/design.md)、[阶段记录](docs/stages.md)和[实际输出](evidence/verification.txt)。

## 模型与边界

单根刚性水平梁叠在单根刚性梁上，永久码头占据 x ≤ 0，竖向重力均匀。每道接缝的支承是两梁横向区间的交集。自顶向下累计质量 M 和一阶矩 Q，某接缝上方整叠的质心是 Q/M。接触须有正宽度，且 Q ≥ M·L、Q ≤ M·R，才有平衡解。恰在边界时允许零余量。单位为 cm、kg，矩使用共同重力因子约去后的 kg·cm。套环标的是包含配重后的等效质心，不是一个额外质量。失败后展示姿态示意，没有碰撞或真实工程载荷预测。

## 参考与素材

2026-12-01 查读三项参考。下面列出读到的部分、采用的具体决定及差距。

- Paterson、Zwick，《Overhang》，定义 1、图 3、§3。通用多块同层的平衡可行性依赖多点受力，图 3 展示多种支承/配平集合。本作选用单接触链，允许异重梁和翻转质心，逐层矩的判定可在线性时间完成。它不能求论文中自由堆形的最优悬挑。[论文 PDF](https://www.cs.tau.ac.il/~zwick/papers/overhang-SODA.pdf)
- OpenStax《University Physics 1》§12.1，式 12.4–12.11 及图 12.3。卡车例说明合质心移出支承会绕边缘倾覆，开发据此采用关于两端的独立矩测试。教材覆盖任意方向力和完整力矩，游戏只保留竖载荷和水平梁。[教材](https://openstax.org/books/university-physics-volume-1/pages/12-1-conditions-for-static-equilibrium)
- PhET《Balancing Act》，公开仓库的 Torque Model、Game Ratios 和 ChallengeFactory 设计笔记。「固定质量 + 可移动质量」与分级可解性启发了预置码头与三条经过回放的见证路线。PhET 还有未知质量推断和随时间的跷跷板角度，当前作品关注连续多层的支承变化。查读的是已归档的公开笔记。[模型](https://github.com/phetsims/balancing-act/blob/19f5f0e6ddf10963aec31d5d28ad5b25c1954757/doc/model.md) · [实现笔记](https://github.com/phetsims/balancing-act/blob/19f5f0e6ddf10963aec31d5d28ad5b25c1954757/doc/implementation-notes.md)

所有梁、岸线、船、灯塔、界面、默认关卡及棋谱为本项目原创。没有打包第三方参考文字、图片、字体或游戏代码。界面使用设备已有的 Georgia/Arial/等宽字体回退。设计流程实际采用 [codex-designer 原生 Wish 分支](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native) 的 SKILL.md、design-methodology、wish-toolkit（读取日 2026-12-01），并在本机 Chromium 内实际操作、截图。其余 toolkit 项仅作工具选择说明。这个游戏的趣味性是设计假设，尚无真人试玩调查。

[独立评审、问题与复验](docs/reviews/README.md)
