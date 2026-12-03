# 轮廓对位

两份母版的「B」各有两个内孔与一条外框。粗体的第一个内孔在上，常规体的第一个内孔在下。直接按文件次序插值会让内孔相互穿越。轮廓对位检查点数、曲线类型和方向，给出每个轮廓在目标母版中的编号和起点。设计师复核后，可把补丁产生的 GLIF 放回目标 UFO 的字形文件位置。

![DejaVu B 的 550 字重](evidence/result/preview.svg)

## 运行

需要 Python 3.10 或以上和 requirements.txt 中的包。样例已随项目保存；运行演示无需联网、安装系统字体或另行下载素材。

```sh
python -m pip install -r requirements.txt
python demo.py
python -m unittest -v
```

演示在新临时目录内创建结果，并打印 SVG 位置。要保留在指定位置可用 `python demo.py --out 我的试样`。下面的命令读两份 UFO 的默认字形层，从其 contents.plist 定位名为 B 的 GLIF。可将 designspace 和字形参数替换为两个 GLIF 文件路径。

```sh
python glifmatch.py analyze --designspace samples/Study.designspace --glyph B -o patch.json
python glifmatch.py apply --designspace samples/Study.designspace --glyph B --patch patch.json --t 0.5 -o output
python verify_demo.py output
```

多母版 designspace 可追加 `--sources Regular Bold` 指定两个来源名称。t 是两份选中母版之间的线性权重，取值从 0 到 1，默认居中。直接提供 GLIF 时由设计师确认两份字形使用相同的字体单位。

## 审核与写回

- `patch.json` 记录字形名，两份输入的 SHA-256，归一化几何代价和全部满足整体容差的候选。编号和起点从零计。shift 为目标原始点列表中将被移到第一个位置的下标。
- `ready` 表示在给定容差下只有一个最优组合。字形的大幅旋转、部件位置交换都可能让数值最优解偏离设计意图，仍需查看预览。
- `ambiguous` 表示至少一行有多个候选。先看每行 choices，再为有歧义的行重复指定 `--choose 源:目标:起点`。两条轮廓申请同一目标或组合总成本超限都会终止。需放宽几何容差时，在 analyze 上调整 `--tolerance` 并重新生成补丁。
- `incompatible` 报告轮廓数量、点数、线段类型或方向的问题，退出码为 2。组件、开放轮廓、零有向面积以及格式错误会在读取时给出诊断。
- `output/aligned.glif` 可替换目标 UFO 的同名字形。先在目标 UFO 的副本中定位对应图层的 `glyphs/contents.plist` 项，再用该 GLIF 替换映射文件。目标字形的点、控制柄、标识符、锚点与 lib 字典随文件保存。输入源文件由工具只读打开。
- `instance.glif` 是插值后的轮廓、共同 Unicode 与线性字宽，`preview.svg` 用原生二次、三次贝塞尔路径呈现，`review.tsv` 可在表格软件内复核。工具在新目录成套交付这些文件。

## 判定方法

以每份字形控制点包围盒的中心和平面最大跨度做平移和统一缩放。有向面积按曲线积分，允许全控制点二次轮廓。遍历目标轮廓全部循环位移，只有逐点 incoming segment 类型一致且绕向一致的候选可以进入匹配。代价是归一坐标中所有点（包含控制柄）平方距离的均值。每条轮廓在总成本内等权。SciPy 求解整张双分图的最小成本一一指派。依次固定某条边，在余下矩阵重新求解，得到该候选能达到的最低总成本。保留与整体最优差距在 tolerance 以内的起点和目标。默认绝对容差 1e-8，另留 1e-14 浮点比较余量。

工具只处理一对 GLIF 2 闭合轮廓母版。方向矛盾、组件分解、点数变化或需要增删点的情况交给字体编辑器。有向面积为零的路径缺乏可靠的方向信号。文件中独立的起点、普通与光滑点等属性都跟随目标点重新排序。中间字形仅用于检查外形、字距和编码。

## 样例与对标

样例直接提取自 DejaVu Sans 2.37 常规体和粗体的 B，保留原始节点次序。两份样例各 33 点、3 条轮廓。复核值依次是常规体轮廓 0 → 粗体 1 / 起点 7、轮廓 1 → 粗体 0 / 起点 7、轮廓 2 → 粗体 2 / 起点 8。上游字体采用 Bitstream Vera 许可及 DejaVu 的公有领域增补，随附完整许可和重建脚本。项目负责人为 /root/p07。[字体来源](https://dejavu-fonts.github.io/) · [随附许可](samples/FONT-LICENSE.txt) · [重建样例](samples/rebuild.py)

| 参照及查看方式 | 本项目验证的能力 | 范围 |
| --- | --- | --- |
| Glyphs Handbook 的插值与路径顺序操作说明 | 逐轮廓复核两个内孔顺序和起点，人工选择并列项 | 命令行逐字形复核。[手册](https://handbook.glyphsapp.com/interpolation/) |
| UFO 3 GLIF 规范及本机 fontTools GLIF 读写器 | 包含 leading off-curve 的闭合路径、合法类型顺序、保留目标点属性，在原格式写回 | 组件和开放路径给出诊断。[GLIF 规范](https://unifiedfontobject.org/versions/ufo3/glyphs/glif/) |
| fontTools varLib.interpolatable 文档及本机 4.61.1 检查器 | 同一真实 B 的原始与对位母版进行静态检查及实际 gvar 编译，比较节点与轮廓顺序 | 本项目输出局部修补与中间字形。[诊断器](https://fonttools.readthedocs.io/en/latest/varLib/interpolatable.html) |
| fontmake 的 UFO/designspace 构建工作流文档 | 通过 fontTools 独立编译最小双母版 TrueType，再实例化 550 字重 | 测试限定在样例字形，使用本机 varLib 后端。[构建工具](https://github.com/googlefonts/fontmake) |

## 研发与复现

V0 的五组测试包含已知轮廓置换加起点偏移、重复轮廓歧义、曲线写回与手算中点、不兼容方向或节点数、组件及开放路径。[V0 原始结果](evidence/v0-tests.txt)

V1 使用原始设计空间执行完整 CLI。独立脚本重新调用 GLIF 点笔解析器，用已知 B 的对应表逐点核验中点，循环规范化核验目标曲线几何等价。再以 FontBuilder 编译两份最小 TrueType，通过 varLib 生成可变字体，重新打开后取得 wght=550 实例。33 点 GLIF 误差为零，实例与整数字体中点间的最大误差为半个字体单位，字宽 1483。[独立读回脚本](verify_demo.py) · [编译读回记录](evidence/v1-compile.json) · [复核表](evidence/result/review.tsv)

## 歧义复核台

用 `review` 将任意兼容母版的补丁转换成自包含 HTML，浏览器直接打开即可。在三个面板比较原图、试排和目标，滑块有从 0.0 到 1.0 的 11 个位置。点击任一面板下的「放大」可单独检查该面的编号和起点，按 Esc 或「关闭」回到当前选择。浏览器在确认全部歧义、目标唯一且总成本允许后给出写回参数。

```sh
python glifmatch.py analyze samples/ambiguity-a.glif samples/ambiguity-b.glif -o cross.json
python glifmatch.py review samples/ambiguity-a.glif samples/ambiguity-b.glif --patch cross.json -o cross.html
python glifmatch.py apply samples/ambiguity-a.glif samples/ambiguity-b.glif --patch cross.json --choose 0:1:0 --choose 1:0:0 -o cross-result
```

两个分开的方框从水平排列移动到竖直排列，两种一一对应有相同成本。点击候选可试排两条不同的中间轨迹。[离线歧义复核台](evidence/ambiguity-review.html) · [真实字形复核台](evidence/real-review.html)

### V2 与 V3

独立审查在 V1 冻结快照 f9edf348 上复现两个问题。设计空间中的 1000 与 2048 UPM 被当成相同单位，且 JSON 顶层为列表时出现堆栈。V2 从各 UFO 的 fontinfo 读取有限正数 unitsPerEm，数值不同或欠缺时给出来源诊断并拒绝生成补丁。用同单位来源另测错误 JSON，程序退出码为 2，显示「补丁顶层应是 JSON 对象」。[独立反例复跑](evidence/v2-probe.txt) · [回归测试](test_workflow.py)

V3 增加可试排的图形复核台与两组不重叠的对称轮廓。浏览器校验选项生成的参数可真实送入 apply，独立回读的第一个中点为 (−35, 15)。将同一 DejaVu B 的未经修复和修复母版分别送入 fontTools interpolatable，诊断从 8 个节点类型问题、1 个节点数问题、1 个轮廓顺序问题降至空集。[浏览器操作记录](evidence/v3-browser.json) · [编译对照](evidence/v3-compile.json)

Wish 设计比较考虑了四种结构。叠色灯箱能在单一大画布检查细小形变，但同处的双起点容易混淆。连接矩阵适合迅速审核几十条对应，却需要另设图形窗口。逐轮廓翻页卡使触屏单项操作较大，但隐藏了两个轮廓抢占同一目标的情形。最终采用三联印样，将 A、插值、B 保持在同一坐标框内，下方用行内选择逐项修正。纸色衬底、轮廓专色和起点编号均用于识别路径。桌面盲审确认状态与命令清楚，手机盲审发现三联概览缩小时起点编号难读；终版为每一面增加全宽检查并设定最小屏幕字号。[设计方法](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native) · [桌面截图](evidence/ambiguity-review.png) · [手机概览](evidence/ambiguity-review-mobile.png) · [手机全宽检查](evidence/ambiguity-review-detail.png)

浏览器验收脚本需要 Playwright 与本机 Chromium，可用 `python verify_review.py --screenshot proof.png` 重现。运行主程序及 HTML 成品只需前述 Python 包和普通浏览器。研发时实际使用 Python 3.12、fontTools 4.61.1、NumPy 2.3.5、SciPy 1.17.0，依照 Superpowers 的测试先行与完成前复核方法运行回归，按 Wish 的设计与盲审方法检查真实截图。

[独立终验](../_lab/batches/20261202-713f199d/reviews/P07/final.md) · [需求与参照](../_lab/batches/20261202-713f199d/references.md) · [批次集成测试](../_lab/batches/20261202-713f199d/integration-tests.md)
