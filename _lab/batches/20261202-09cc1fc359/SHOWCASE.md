# 16 项作品体验导览

批次 `20261202-09cc1fc359`。有浏览器时可以动手画、下棋和试听；做工程工作时可以取一份真实导出物核对格式；六项实验都附有可修改的输入和可追查的原始结果。

[下载五作离线体验包](browser-pack.zip?raw=true) · [解压方法与浏览器实测](BROWSER-PACK.md) · [五项浏览器作品](#browser) · [五项工具](#tools) · [六项可复现实验](#experiments) · [批次索引与评审记录](README.md)

以下命令各自从仓库根目录运行，使用 Python 3 和兼容 Bash 的终端。P02、P04、P11 另需在 Python 虚拟环境中安装各项目 `requirements.txt`。导出命令会在相应项目目录下创建新文件或目录，复跑时请换一个尚未使用的输出名。

<a id="browser"></a>

## 在浏览器里创作、对弈和试听

每条命令启动一个本地服务。把紧随命令的网址粘到浏览器地址栏，即可体验原生交互。GitHub 上的 HTML 文件链接用于查看源码。

### P12　流色印版

在同一幅海岬像素画上，让波光、落日与灯塔按各自的节拍换色。打开「新建 / 示例」载入海岸，调整一条色带的方向或步长，播放后导出帧表。ZIP 内含普通 RGBA PNG 和每帧时长，可直接交给精灵播放器。单次导出限 240 帧，长周期需要选择片段。

```sh
(cd cycle-plates--09cc1f--p12 && python3 -m http.server 8922 --bind 127.0.0.1)
```

浏览器打开 `http://127.0.0.1:8922/`。

[使用说明与源码入口](../../../cycle-plates--09cc1f--p12/README.md) · [交互页面源码](../../../cycle-plates--09cc1f--p12/index.html) · [海岸工程](../../../cycle-plates--09cc1f--p12/samples/coast.cycle.json) · [海岸帧表 ZIP](../../../cycle-plates--09cc1f--p12/samples/coast-frames.zip) · [触控局部绘画](../../../cycle-plates--09cc1f--p12/evidence/touch-loupe.png)

<a href="../../../cycle-plates--09cc1f--p12/evidence/desktop.png"><img src="../../../cycle-plates--09cc1f--p12/evidence/desktop.png" width="480" alt="落日海岬画布、三条色带与下方预览帧"></a>

### P13　芽线棋桌

从「双叶湾」残局的 C 出发，沿左侧空地接 D，在新线上点一下种下 F，再换手。棋盘按连线围出的面判定哪些种点还能相接，可回看每笔和剩余枝数。几何接触以曲线中心线判定。小屏证据来自 Chromium 触控模拟。

```sh
(cd sprout-atlas--09cc1f--p13 && python3 -m http.server 8923 --bind 127.0.0.1)
```

浏览器打开 `http://127.0.0.1:8923/`。

[使用说明与源码入口](../../../sprout-atlas--09cc1f--p13/README.md) · [交互页面源码](../../../sprout-atlas--09cc1f--p13/index.html) · [终局画面](../../../sprout-atlas--09cc1f--p13/evidence/finished.png) · [窄屏狭道](../../../sprout-atlas--09cc1f--p13/evidence/narrow-channel.png)

<a href="../../../sprout-atlas--09cc1f--p13/evidence/drawing.png"><img src="../../../sprout-atlas--09cc1f--p13/evidence/drawing.png" width="480" alt="双叶湾棋面上正在绘制的一手"></a>

### P14　四角归王

在 11×11 的 Fetlar 棋盘轮流移动攻守双方，先选「合上围城」残局学习怎样封住整支守军，再从标准局护王至角堡。终局会给出理由，棋谱可以下载重放。内置练习棋手使用本地启发式，棋力尚未经真人测定。

```sh
(cd corner-king--09cc1f--p14 && python3 -m http.server 8924 --bind 127.0.0.1)
```

浏览器打开 `http://127.0.0.1:8924/`。

[使用说明与源码入口](../../../corner-king--09cc1f--p14/README.md) · [交互页面源码](../../../corner-king--09cc1f--p14/index.html) · [围城棋谱 JSON](../../../corner-king--09cc1f--p14/evidence/ring-game.json) · [窄屏角堡逃脱](../../../corner-king--09cc1f--p14/evidence/mobile-escape.png)

<a href="../../../corner-king--09cc1f--p14/evidence/desktop-ring.png"><img src="../../../corner-king--09cc1f--p14/evidence/desktop-ring.png" width="480" alt="合上围城残局结束时的围线与胜负说明"></a>

### P15　环轨吃子

打开「初识弯道」，点 C5 预览青子 B5 的吃子路线。拖动「分段看路线」查看棋子从哪个交点进入外环，再确认吃子。试过一条路线后，可在「四径会合」比较同一对端点的四条走法。相同局面同方第三次出现或连续 80 手无吃子，按本作约定判和。

```sh
(cd loopward-capture--09cc1f--p15 && python3 -m http.server 8925 --bind 127.0.0.1)
```

浏览器打开 `http://127.0.0.1:8925/`。

[使用说明与源码入口](../../../loopward-capture--09cc1f--p15/README.md) · [交互页面源码](../../../loopward-capture--09cc1f--p15/index.html) · [同屏完整棋谱](../../../loopward-capture--09cc1f--p15/evidence/local-match.json) · [人机棋谱](../../../loopward-capture--09cc1f--p15/evidence/solo-match.json)

<a href="../../../loopward-capture--09cc1f--p15/evidence/desktop-route.png"><img src="../../../loopward-capture--09cc1f--p15/evidence/desktop-route.png" width="480" alt="B5 通往 C5 的单环吃子路线"></a>

### P16　回录之室

播放原创短曲《门里》，将试听点移到约 1.98 秒，选择第八代并按下对听按钮，可在相同元音位置听到反复卷积后的共振。再导出从原声到所选代数的整段演出。三个房间均为合成声学模型，导入上限为 8 秒 PCM WAV。

```sh
(cd room-palimsest--09cc1f--p16 && python3 -m http.server 8926 --bind 127.0.0.1)
```

浏览器打开 `http://127.0.0.1:8926/`。

[使用说明与源码入口](../../../room-palimsest--09cc1f--p16/README.md) · [交互页面源码](../../../room-palimsest--09cc1f--p16/index.html) · [同一元音前后试听 WAV](../../../room-palimsest--09cc1f--p16/evidence/v3/same-vowel-ab.wav) · [完整演出 WAV](../../../room-palimsest--09cc1f--p16/evidence/v3/stair-programme.wav)

<a href="../../../room-palimsest--09cc1f--p16/evidence/v3/desktop-same-position.png"><img src="../../../room-palimsest--09cc1f--p16/evidence/v3/desktop-same-position.png" width="480" alt="水泥楼梯间第八代的频谱和对听位置"></a>

<a id="tools"></a>

## 从输入文件到可核对的导出物

### P05　鼓轨换谱器

将两条相邻鼓击按映射表转换成目标鼓组，逐音符核对开启、释放和压力事件。遇到目标键仍在发声的合流会阻止写出。可对比转换后的标准 MIDI 与离线渲染试听；真实踏板的音色编号和闭镲行为仍需上机核对。

```sh
(cd drum-map-press--09cc1f--p05 && python3 -B drum_map.py convert samples/adjacent.mid --track 2 --channel 10 --map samples/merged.csv --output take-gm.mid --report take-gm.json)
```

[使用说明与源码入口](../../../drum-map-press--09cc1f--p05/README.md) · [转换与冲突修复记录](../../../drum-map-press--09cc1f--p05/evidence/demo/transcript.txt) · [完整鼓组转换 MIDI](../../../drum-map-press--09cc1f--p05/evidence/session/session.mid) · [会话音频 OGG](../../../drum-map-press--09cc1f--p05/evidence/session/session.ogg)

### P06　街机分卷归档台

用项目附带的原创父卷和子卷重建 clockj。审计会说明为何跳过错误的同名片，改从父卷选取 blue-label.bin；打包后逐片重读并核对内容。支持清单带 CRC 和 SHA-1 的平面 ROM ZIP，含 CHD 或无法补全的外部设备会阻断交付。

```sh
(cd clonezip-forge--09cc1f--p06 && python3 -B clonezip.py --xml examples/input/list.xml --machine clockj --source clockj=examples/input/clockj.zip --source clock=examples/input/clock.zip --out my-clockj)
```

[使用说明与源码入口](../../../clonezip-forge--09cc1f--p06/README.md) · [重建的原创 ZIP](../../../clonezip-forge--09cc1f--p06/evidence/rebuilt/clockj.zip) · [取片来源记录](../../../clonezip-forge--09cc1f--p06/evidence/rebuilt/audit.json) · [原生 MAME 复核](../../../clonezip-forge--09cc1f--p06/evidence/v3-native.json)

### P07　OBS 素材迁移台

演示会在临时目录模拟迁盘、寻找文件、确认同名候选、写出新的场景集合并再次检查。UUID 绑定能在两张同名图片交换场景顺序后跟随原来的源。工具修改受支持源的本地文件字段，未知插件自己的路径语义仍由使用者处理。

```sh
(cd obs-media-rehome--09cc1f--p07 && python3 -B demo.py)
```

[使用说明与源码入口](../../../obs-media-rehome--09cc1f--p07/README.md) · [重排后的修复集合](../../../obs-media-rehome--09cc1f--p07/evidence/uuid/fixed.json) · [OBS 原生重开记录](../../../obs-media-rehome--09cc1f--p07/evidence/uuid/obs/reopen.json) · [OBS 重开的片尾图](../../../obs-media-rehome--09cc1f--p07/evidence/uuid/obs/teal-obs.png)

### P08　双面贴片坐标转换台

把 KiCad 导出的双面贴片坐标转成装配 CPL，并用已知参照点检查视角和旋转。校准样板 R2 的两次故意误配分别偏离 14 mm 和 20°，修好配置后可以原路径重试。检查范围取决于所列参照元件，实际板件仍需核对首件和元件库。

```sh
(cd placement-turntable--09cc1f--p08 && python3 -B turntable.py examples/mm.csv examples/profile.json --checkpoints examples/triangle-checkpoints.json --out triangle-checked)
```

[使用说明与源码入口](../../../placement-turntable--09cc1f--p08/README.md) · [可打开的 CPL 坐标](../../../placement-turntable--09cc1f--p08/evidence/v3/verified/cpl.csv) · [逐点变换轨迹](../../../placement-turntable--09cc1f--p08/evidence/v3/verified/trace.json) · [错误与重试实录](../../../placement-turntable--09cc1f--p08/evidence/v3/native-recovery.txt)

### P09　音系排序证据簿

给定描述候选发音的违反数和一组观测，查询 /choice/ 有哪些候选可能严格胜出。输出为 [x] 和 [y] 各给一份排序，并指出 [z] 被哪一对表行排除。穷举交叉核验限七列，每份见证只承诺相应输入的可行性。

```sh
(cd strata-tableau--09cc1f--p09 && python3 -B strata.py predict examples/prediction-training.tsv examples/unseen.tsv --check)
```

[使用说明与源码入口](../../../strata-tableau--09cc1f--p09/README.md) · [课堂预测实录](../../../strata-tableau--09cc1f--p09/evidence/revision/predictions.txt) · [原始训练表](../../../strata-tableau--09cc1f--p09/examples/prediction-training.tsv) · [冲突课表实录](../../../strata-tableau--09cc1f--p09/evidence/session/disputed.txt)

<a id="experiments"></a>

## 六项可复现实验

### P01　整数分拆的余量窗口

用固定种子抽 8 份和为 12 的分拆。JSON 逐次记录余量和接纳门槛；本例 15 次提议得到 8 份。另可对照前缀抽取的随机位开销与全动态规划。速度和批量交叉点依赖实现及硬件，实验未支持预先设定的中批量优势。

```sh
(cd partition-tilt-window--09cc1f--p01 && python3 -B run.py --n 12 --k 3 --q 2/3 --batch 8 --seed 17 --trace 24)
```

[使用说明与源码入口](../../../partition-tilt-window--09cc1f--p01/README.md) · [可重放示例](../../../partition-tilt-window--09cc1f--p01/samples/exact-replay.json) · [前缀抽取的逐法成本](../../../partition-tilt-window--09cc1f--p01/evidence/v3-exact/costs.csv)

### P02　状态合并后，记住前一步何时值得

在带噪 XOR 链中，两步 Chapman–Kolmogorov 残差为零，然而知道前一位，仍可把下一步为 1 的条件概率从相同表观状态分成 0.2 与 0.8。比较不同训练量的留出对数损失。输入需有唯一平稳分布，结论描述这些指定模型。

```sh
(cd macrostate-memory--09cc1f--p02 && python3 -B study.py run --input examples/noisy-xor.json --lags 1 2 3 6 --lengths 100 10000)
```

[使用说明与源码入口](../../../macrostate-memory--09cc1f--p02/README.md) · [XOR 链实测](../../../macrostate-memory--09cc1f--p02/evidence/v3-xor.json) · [稳态实验图](../../../macrostate-memory--09cc1f--p02/evidence/study/stationary.svg) · [逐种子损失](../../../macrostate-memory--09cc1f--p02/evidence/study/paired.csv)

### P03　有限历史能学准末次成功停止点吗

根据过去的机会序列选一个门槛，之后在第一次成功时停止。示例中经验规则在第 4 个时刻停下并取胜。试验里合并邻近位置的数据，在 16 条历史、48 个时刻的渐变曲线上提高 0.162 个百分点，却在尖峰曲线上降低 7.152 个百分点。结论取决于独立机会模型和窗口宽度。

```sh
(cd last-success-learning--09cc1f--p03 && python3 -B run.py demo samples/shift.json)
```

[使用说明与源码入口](../../../last-success-learning--09cc1f--p03/README.md) · [可复放演示输出](../../../last-success-learning--09cc1f--p03/results/demo.json) · [预定对比与区间](../../../last-success-learning--09cc1f--p03/results/full/hypothesis.json) · [多历史追加实验](../../../last-success-learning--09cc1f--p03/results/multisample/boundaries.json)

### P04　容量一处变动后还能沿用多少最小割

变动一条边，比较多对端点的割值，查看哪些答案沿用旧树切面，哪些要重新求流。样例有 16 种缺证点对，自适应策略重建一次，仅用 8 次热求流。多次更新须重新准备快照，初建旧树的成本有时会抵消节约。

```sh
(cd cut-tree-reuse--09cc1f--p04 && python3 -B cli.py examples/distinct.json --method adaptive --audit)
```

[使用说明与源码入口](../../../cut-tree-reuse--09cc1f--p04/README.md) · [样例完整证书](../../../cut-tree-reuse--09cc1f--p04/evidence/adaptive-tree.json) · [留出批次比较](../../../cut-tree-reuse--09cc1f--p04/evidence/revision-summary.md)

### P10　缺失的晶面

检查金刚石 222 的每个相位项及其精确抵消，然后与保持晶体对称性的键中点反例比较。理想等权点基元使 222 为零，但保持相同对称性的密度仍能产生该反射。这里采用标量单次散射模型，录入晶胞和有理坐标受项目格式限制。

```sh
(cd bragg-ledger--09cc1f--p10 && python3 -B bragg.py inspect examples/diamond.json 2 2 2)
```

[使用说明与源码入口](../../../bragg-ledger--09cc1f--p10/README.md) · [222 相位账本](../../../bragg-ledger--09cc1f--p10/evidence/diamond222.txt) · [与 200 比较](../../../bragg-ledger--09cc1f--p10/boundaries.md) · [对称操作原始表](../../../bragg-ledger--09cc1f--p10/evidence/symmetry-operations.csv)

### P11　临界点环绕簿

给每种方法相同的 48 次频响求值预算。课堂样例在 K=0.05 时，固定网判断稳定，自适应加极点锚定发现两个右半平面根。可用输出坐标重画两条环绕轨迹，对照闭环多项式的根。另附自适应漏检输入；这里比较求值次数，总运行时间未纳入预算。

```sh
(cd nyquist-witness--09cc1f--p11 && python3 -B run.py examples/lesson.json --methods fixed anchored_static unanchored_adaptive adaptive --out replay-four)
```

[使用说明与源码入口](../../../nyquist-witness--09cc1f--p11/README.md) · [四方法实测汇总](../../../nyquist-witness--09cc1f--p11/evidence/v3/lesson-four/summary.csv) · [固定网轨迹](../../../nyquist-witness--09cc1f--p11/evidence/v3/lesson-four/gain-01-fixed.csv) · [自适应漏检样例](../../../nyquist-witness--09cc1f--p11/examples/adaptive-miss.json)
