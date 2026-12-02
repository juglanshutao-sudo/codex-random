# Flip Register

<!-- batch-55f5-release -->
**V3 已验收。** 三次调色改变六帧中的 1,119 个色点；独立解码核实 8,960 个索引及七帧共 1,073 ms。[已复验源码 fee6a29](https://github.com/juglanshutao-sudo/codex-random/tree/fee6a29c42d4bafedbada4707c2458e4f5484051/flip-register--55f5--p11) · [visualqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P11-visualqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

在 40 × 32 格的画板上制作手绘像素动作。打开时，原创六帧飞蛾 **Ember moth** 展开、收拢再展开翅膀。每一帧独立保存色号矩阵和曝光毫秒数。交付给程序员的是一份带透明索引的 PNG 图集和一张逐帧时序表，空白停顿也占有完整的矩形和时长。

![用三个索引色改绘的 Lunar moth 工程](evidence/v3-desktop.png)

## 使用

在此目录运行以下命令，然后在浏览器打开 <http://127.0.0.1:8000>。应用完全在浏览器中运行，制作或导出不需要账户、服务器保存或外部素材。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

1. 点选八种墨色之一，然后在画板上点按或拖动。快速拖动也会在相邻采样点之间补画像素。选 **Eraser** 可恢复透明。键盘用户用 Tab 聚焦画板、方向键移动、Enter 或空格落笔、Delete 或 Backspace 擦除。
2. 点击底部缩略图切换帧，**Insert** 添加继承当前时长的透明帧，**Duplicate** 复制独立的像素和曝光，**Delete** 移除所选帧。最少一帧。**Onion skin** 用半透明紫色显示前一帧的轮廓，第一帧参考循环中的最后一帧；导出不带网格或参考层。
3. 在 **Exposure** 输入 20–5000 的整数毫秒并按 Enter，或用两侧按钮按 10 ms 调节。**Play loop** 从当前帧开始播放。点击 **Pause** 在眼前的帧继续编辑。
4. 标题旁的铅笔可以改名。**Save project** 下载 JSON 工程，**Open** 可恢复名称、色表、每格色号、帧序和曝光。更换已有修改的工程时有确认框。浏览器标签页关闭前请保存。
5. 在 **Ink palette** 选择色块后按 **Edit ink**。对话框先显示使用该色号的格数和帧数。可输入六位十六进制色码或使用颜色选择器，**Apply to clip** 将新颜色应用到整段动画。无论在哪一帧改色，同一色号的像素都与色表同步。
6. **Undo / Redo** 可按整笔撤销拖绘，也支持单次键盘落笔、修改曝光、调色、增删帧和改名。Ctrl/Cmd+Z 撤销、Ctrl/Cmd+Shift+Z 重做。连续撤销后开始新编辑会清除旧的重做分支。最近 40 步保存在当前会话中，另开工程会重置历史。
7. **Export atlas** 下载 ZIP，里面的 `atlas.png` 按从左到右的顺序排帧，`timing.json` 给出源矩形、`start_ms`、`duration_ms` 和循环总时长。绘图、回放、保存与导出使用同一份帧数据。

用 **Open** 打开 [已编辑工程](examples/ember-study.flip.json)，然后播放。第 4 帧从 350 ms 起全透明并持续 373 ms，第 5 帧在 723 ms 进入。另有同一工程的[实际图集导出](examples/ember-study-atlas.zip)。连续替换三个色号后，六帧的 1,119 个像素变色。图集保留原有索引值与全部七段曝光。[换色后的工程](examples/lunar-moth.flip.json) · [换色后图集](examples/lunar-moth-atlas.zip) · [手机触屏实测](evidence/v3-mobile.png)

## 需求证据和参照

2019 年 11 月 18 日，Milan_Kladivko 介绍了用 Aseprite CLI 给引擎供应打包图集与 JSON 的做法。当时的裁空处理省略了透明帧和它的时长，导致类似电火花的停顿无法恢复。开发者回复将在后续版本修复。2021 年 12 月 3 日，GodOfTetris90 举例说明动作内有 140 ms、90 ms 等不等长帧，向程序员传达为单个 FPS 很难。由此推断，这类交付需要可独立核对的时序，而非平均帧率。这里给出的改进是数据层面的可观测结果，未组织画师用时实验。[空帧记录](https://community.aseprite.org/t/json-missing-empty-frame-meta-duration-needed/4239) · [不等时长交接](https://community.aseprite.org/t/help-with-animation/12008)

| 2026-12-01 查阅 | 观察与采用 | 与完整参照的差距 |
|---|---|---|
| [Aseprite 的图集文档](https://www.aseprite.org/docs/sprite-sheet/) | 横排、竖排、矩阵和 padding 会改变导入坐标。这里为每个横排矩形写入显式坐标。 | 固定画布与单轨，无标签、多层选择、紧凑打包或图集反向导入。 |
| [Piskel 的编辑器说明](https://www.piskelapp.com/) | 编辑器提供可调延时的即时动画预览和 PNG/ZIP 输出。此处帧条在笔画中实时更新，回放尊重单帧曝光。 | 无独立的实时播放副窗、GIF 编码器或多层编辑。 |
| [Godot 的 2D 动画教程](https://docs.godotengine.org/en/stable/tutorials/2d/2d_sprite_animation.html) | SpriteFrames 的图集流程先指定行列再选择帧。固定矩形让每个源区域可由横排坐标重建。 | 提供通用元数据，接入引擎仍需绑定帧时长。 |

2026-12-02 查阅 Aseprite 的索引色说明。文档将像素描述为指向色表的索引，修改单一表项可以改变所有引用它的像素。V1 需要手改 JSON 才能试配色；当前版本可以在画板内看到换色影响范围，应用后回放或一键撤回。此处采用八个可绘色号，Aseprite 支持最多 256 色。[Aseprite 色彩模式](https://aseprite.org/docs/color-mode/)

## 数据模型和设计

单件作品负责人负责项目设计、实现、样图与浏览器操作。图标、飞蛾的翼形、纹理、躯干、六姿态的形变和测试素材均为此项目原创。规律的网格、低饱和紫色画板、独立工具栏和帧条源于登记工作台的构想。四个布局方案与取舍见[设计记录](evidence/design.md)。按键、边框和选中符号提供色彩之外的状态反馈；播放由用户启动。

`model.js` 验证 1–32 帧、40 × 32 格和九个色表项（0 表示透明，1–8 为可绘色），计算半开时间区间与画布命中；`specimen.js` 原创色块构造飞蛾；`studio.js` 处理真实指针/键盘和文件输入输出；`codec.js` 写入 PNG 的 PLTE、tRNS、CRC、压缩扫描行与 ZIP 目录。PNG 是颜色类型 3 的索引图。所有颜色、画面和时序进入可读工程文件。应用使用系统字体和原生 Canvas、CompressionStream API，无运行时包或网络请求。

## 复验

```sh
node tests/spike.cjs
python tests/browser.py
python tests/review.py
python tests/workflow.py
```

浏览器测试需 Python 3、Playwright、Pillow 以及位于 `/usr/bin/chromium` 的 Chromium。它会在临时目录和临时本机端口工作，可用 `python tests/browser.py --out /tmp/flip-record` 保存截图与实际下载。Python 的 zipfile 和 Pillow 从浏览器下载物逐个核对 8,960 个调色板索引、透明色、所有矩形、7 个时长及总长 1,073 ms。时间测试通过浏览器虚拟时钟推进真实的 requestAnimationFrame 播放循环。[阶段记录](evidence/stages.md) · [V0 实测](evidence/v0.txt) · [V1 实测](evidence/v1.txt) · [导入色表及对话框复验](evidence/v2-after.txt) · [改色、撤销与成品解码](evidence/v3.txt)

## 边界与许可证

工程使用固定尺寸单层画布。支持索引 PNG 图集，音频与 GIF 交付尚未覆盖。显式零色号构成透明停顿；它仍占据图集空间。浏览器在后台可暂停显示刷新，恢复后按累计时间跳到应显示的帧。使用现代浏览器。只在 Linux Chromium 进行了真实浏览器和模拟触控验证，未声称通过真机 Safari 测试。代码、UI 图形、飞蛾、导出示例和文档采用 [MIT](LICENSE)。外部文档仅作研究参照。
