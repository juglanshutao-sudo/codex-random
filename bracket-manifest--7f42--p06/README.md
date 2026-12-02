# Bracket Manifest · 曝光包围清单

全景摄影师在 HDR 合并前，给出一个 JPEG/TIFF 目录及相机实际使用的**有序曝光模式**。工具按机身复原顺序，输出可交给后期脚本的完整组，同时保留需要人工核对的原片路径、读到的 EXIF、缺档和重复档。

## 运行

在本目录用 Python 3.12 及 Pillow 13 运行。只读取图像元数据。

```sh
python -m pip install -r requirements.txt
python bracket_manifest.py examples/captures --pattern=-2,0,2 -o manifest.json
```

样例有 15 张照片。程序返回 **1**，表示有 2 个可交接组，另有 9 张需复核。打开 [样例输出](evidence/manifest.json) 可见，Z7、Z9、Z1 跨分钟组成第一组。同型号的第二台机身缺少 0 EV，第一台稍后的组重复 0 EV，三个同刻文件保留在一起等待人工确认。三个 TIFF 通过拍摄设置推算相对级差。用以下命令取出每个候选合并组的相对路径数组。

```sh
python -c 'import json; print(json.dumps([g["paths"] for g in json.load(open("manifest.json"))["groups"] if g["status"] == "complete"], ensure_ascii=False))'
```

退出码 0 表示输入全部进入完整组，1 表示报告已生成且有待复核帧，2 表示输入、参数或写入错误。省略 `-o` 输出 JSON 到 stdout，计数写入 stderr。指定的 JSON 会原子替换。输入必须是目录，递归匹配大小写不敏感的 jpg、jpeg、tif、tiff 扩展名。

## 拍摄约定与判断依据

- 默认模式为 −2、0、+2 EV，实拍如用中心优先顺序，应指定 `--pattern=0,-2,2`。偏移绝对值直接与 ExposureBiasValue 对照，以 `--tolerance 0.12` EV 包含端点匹配。用户需将相机整体曝光补偿计入模式。目标档位的容差区间必须互不重叠。
- 默认以生产商和 BodySerialNumber 标识机身。同型号的两台机身保持分离。没有机身号时保留原片待核。已从单机存储卡单独拷贝时，可用 `--single-camera CARD-A` 声明身份；如已有元数据表明多机，拒绝此声明。
- 按 DateTimeOriginal、SubSecTimeOriginal 排序。同一机身的时间有 UTC 偏移则换算到统一时基；有的有偏移、有的没有，或有未定时帧，会整机转人工。不同精度的子秒区间重叠时，保留为异议。相同时间及精度下，仅当所有 ImageNumber 存在且唯一时才用它解开顺序。文件名、操作系统文件时间均不参与判断。
- 当相邻记录的时间标签间隔大于 `--max-gap 3` 秒时断组。时间取 EXIF 表示的区间起点，精度以输入标签为限。偏移返回较早的模式档位时开始新组。重复档位留在原组。意外偏移、缺曝光证据、同刻歧义都会隔断两侧的候选组。
- 有偏移标签时，若同组至少两张还带有快门、ISO 和光圈，工具以其中第一张为基准交叉验证。补偿差与设置差超过容差，整组标记 `settings_disagree_with_bias`，在 `settings_check` 列出基准帧、各可比帧、两种差值。无这三个设置的帧仍可用补偿标签单独核验。光照变化和自动测光也可能引起分歧，应查看原片判断。
- 无偏移标签时，要求每张均有正值快门秒数、ISO 和光圈数，计算 `log2(t) + log2(ISO) − 2 log2(N)`，以首帧为基准核对整组相对级差。此方法假设光照近似稳定、相机响应一致、场景相同，且没有改变滤镜和闪光行为。整段长度无法分为整数个组时把该段全数留下。显式补偿和推算证据分段处理。
- JSON 每张输入在 `groups[].paths` 恰出现一次。只有 `complete` 才适合交给批处理。审查 `review` 时对照 `reasons`、`missing_ev`、`repeated_ev` 和 `frames[路径].exif`。分组是对**已提供**文件的元数据检查。目录遗漏、拍摄者移动机位、画面运动或景深变化需要结合原片判断。损坏像素不在元数据读取的检查范围内。多页 TIFF 留待人工拆页。

## 一组不能直接交接的照片

`examples/conflict` 中 3 张 JPEG 的偏移标签分别是 −2、0、+2，实际都记录为 1/400 秒、f/4、ISO 100。运行 `python bracket_manifest.py examples/conflict`，末张相对首张的补偿差为 +4 EV，设置差为 0 EV。程序保留整组 3 张让摄影师复核。[异议清单](evidence/conflict.json)

## 参照、来源与差距

| 参照 | 落地的决定 | 参照能做且本工具未覆盖的部分 |
|---|---|---|
| [Adobe HDR Panorama](https://helpx.adobe.com/lightroom-classic/desktop/process-and-develop-photos/panorama.html) | 以连续拍摄、相同张数和偏移模式作交接门槛 | 渲染 HDR、处理重影和边缘 |
| [Lightroom Classic 自动堆栈](https://helpx.adobe.com/lightroom-classic/desktop/organize-photos-in-lightroom-classic/grouping-photos-stacks.html) | 允许调节相邻时间门槛，并逐组核对曝光模式 | 目录图形预览和手工拖动调整 |
| [Hugin Photos](https://wiki.panotools.org/Hugin_Photos_tab) | 输出组内有序路径供后续建栈 | 像素对齐、控制点与接缝优化 |
| [Pillow EXIF](https://pillow.readthedocs.io/en/stable/reference/ExifTags.html) | 实际读取 Exif IFD，兼容顶层 TIFF 标签 | 厂商 MakerNote 和专用 RAW 解码 |

示例由 [生成器](examples/make_captures.py) 绘制原创灰阶图并嵌入人工设定的 EXIF。测试使用实存 JPEG/TIFF；这些是可复验的仪器测试输入，没有做实机外拍认证。代码、图案、样例和文档使用 [MIT 许可证](LICENSE)。Pillow 使用 [HPND 许可证](https://pillow.readthedocs.io/en/stable/about.html#license)，作为外部依赖。项目目录由 20261201-7f42d6a9/P06/lead 负责。

## 复验

```sh
python evidence/probe_exif.py
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v
```

数据重建可运行 `python examples/make_captures.py 新目录`。验收包括跨分钟、两机交错、缺张、重复、无序同刻、编号与不同子秒精度、错误输入后的报告保护，及整数容差边界的时间差。[阶段记录](evidence/stages.md)

[独立审查、发现的问题与复验](reviews/README.md)
