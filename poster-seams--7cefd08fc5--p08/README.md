# 跨页拼印 · Poster Seams

把本地 PNG 或 JPEG 印成指定毫米宽的教学挂图、纸样或展板。普通打印机逐张输出，按行列编号、成对套准十字和拼装图定位。示例原图为原创教学插图，棋盘、非对称箭头、红圆和跨缝波线便于发现翻转或缺片。

## V3 演示与补印

打开[新版拼装图](examples/v3/assembly.pdf)可在页首看到印张用纸和朝向。对照[四页原件](examples/v3/tiles.pdf)与[两张补印页](examples/v3/replacement.pdf)，补印依序为 R2C2、R1C2，保留原件编号、页面大小、裁切线和套准十字。[新版坐标与原件 SHA-256](examples/v3/manifest.json)

```bash
python studio.py --port 8765
# 在 http://127.0.0.1:8765 点一张纸，再点 Reprint R2C2（名称随选页更新）
python reprint.py examples/v3/tiles.pdf R2C2 R1C2 --out replacements.pdf
python verify_reprint.py
python verify.py
python check_upload.py
python check_studio.py /tmp/poster-v3-shots
```

关闭网页后，用 CLI 指向之前保管的原版 tiles.pdf 即可补印。工具直接复制保存的 PDF 页，原图可已移走。补印顺序由参数指定，用现有输出文件名会报错。旁有 manifest.json 时自动核对页码、纸规、新版原件摘要，可用 `--manifest PATH` 指定归档清单。旧作业缺少摘要时会提示核验级别，仅凭原版页标和现有坐标结构定位。浏览器当前作业支持单张补印，归档批次或多张选印使用 CLI。[逐像素补印实测](evidence/v3-reprint.json) · [桌面工作台](evidence/v3/desktop.png) · [手机工作台](evidence/v3/narrow.png)

## 使用

在本目录运行，Python 3.10+、Pillow 10.1+、ReportLab 4+、pypdf 5+。依赖装好后，命令行和网页均可断网运行。若需首次安装，可使用 `python -m pip install -r requirements.txt`。两种入口共用同一排版实现。

```bash
python studio.py --port 8765
```

浏览器打开 http://127.0.0.1:8765 。示例自动生成。选择本机图片，输入成品宽度；展开纸张设置可改方向、重叠和四边机印区。点 **Lay out sheets** 查看页数。点任意页读取实际覆盖坐标，然后下载印张、拼装图和坐标清单。网页仅在回环地址监听，服务在内存中处理图像。

```bash
python poster.py examples/wave-field.png --width 460 --paper A4 --margins 7 9 12 10 --overlap 12 --out print-job
```

`--out` 指向一个新目录。460 × 331.44 mm 的示例产生 4 张横向 A4（纵向需要 6 张）。可直接打开 [示例印张](examples/v3/tiles.pdf)、[拼装与量尺](examples/v3/assembly.pdf)、[坐标](examples/v3/manifest.json) 和[渲染重拼图](evidence/stitched.png)。自定义纸用 `--custom 220 320`；指定方向用 `--orientation portrait`。机印边距的顺序为左、上、右、下，始终对应最终看到的纸面朝向。

按对应纸规、单面、实际大小 100% 打印 tiles.pdf。先在 A4 上用相同的实际大小设置印 assembly.pdf，用直尺检查 0 到 100 mm 的刻度距离。按拼装图铺纸，沿同色十字之间的直线裁上层纸，在下层同位置十字对齐切口。先拼每一行，再连接各行；最后沿黑色角线裁外周。重叠为零时沿窗边对接，需要背面固定。

## 几何与边界

左上为原点。按 EXIF 旋转 JPEG 并将透明像素铺白，统一用目标宽度与图片宽度之比缩放。纸的四边先留出用户给定的不可印区，再留 5 / 10 / 5 / 5 mm 放编号和套准标；默认 A4 纵向、四边 8 mm 时图窗宽 184 mm。令图窗长度为 A、成品长度为 W、搭接量为 O，分幅张数为 1 + max(0, ceil((W − A)/(A − O)))。分幅原点用精确有理数计算，写入 PDF 时才转成点数；每页以同一幅原图施加裁剪，避免逐页舍入像素。比较有效方向的张数，平手选纵向。半重叠处的套准点在两份纸的同一个成品位置，均位于图像外侧的废边。坐标清单中的 crop 是原图平面毫米边界，右下为开区间；marks 是共享 seams 数组的零基索引。

图片上限 20 MP，网页文件上限 11 MiB；最多 256 张纸，每轴有效图窗至少 50 mm。仅处理首张静态画面，使用 RGB 输出。样例及实际验证为软件渲染；打印机驱动的缩放或走纸偏斜须在现场测量。独立 PDF 量尺使用 A4，不同纸规须分别核实打印设置。

## 复现与检查

```bash
python -m pip install -r requirements-check.txt
python examples/make_image.py
python prototype/probe.py /tmp/poster-v0.pdf
python verify.py --stitched /tmp/poster-stitched.png
python check_studio.py /tmp/poster-screens
```

最后一项需要 Chromium，可通过 `--chromium /path/to/chromium` 指定。会开一个随机回环端口。核验器在临时目录从命令行生成完整工作包，用独立 MuPDF 渲染器读取每张纸的物理尺寸、印刷十字及每一个源像素的覆盖，比较搭接图像和重拼图。实测见[验证结果](evidence/v1-verify.json)、[桌面](evidence/desktop.png)、[窄屏](evidence/narrow.png)及[阶段记录](STAGES.md)。

## 参照与许可

2026-12-02 实际读取以下材料。项目实现及图稿均为此项目原创。第三方工具作为运行依赖或验收工具使用。

- Adobe 的海报打印说明展示实际操作中的比例、重叠、裁切标记和页标签。此处保留这些装配信息并增加毫米坐标与离线示例。输入限定为栅格图。[Adobe Acrobat](https://helpx.adobe.com/au/acrobat/desktop/print-documents/set-up-and-print-pdfs/large-documents.html)
- PosteRazor 的文档描述从栅格图到可组装多页 PDF 的五步向导。此处让宽度与整幅布局同屏，输出可审查的分页清单。PosteRazor 的跨平台打包程序覆盖范围更广。[PosteRazor](https://posterazor.sourceforge.io/)
- Pillow 的 ImageOps 文档说明 exif_transpose 会按 Orientation 标签变换像素并去除该方向信息。输入宽高取方向归一后的像素，透明区在 RGB 印张上合成白色。项目没有颜色配置文件打样流程。[Pillow ImageOps](https://pillow.readthedocs.io/en/stable/reference/ImageOps.html#PIL.ImageOps.exif_transpose)
- 视觉实现参考固定提交的 SKILL.md 和两份设计材料；[方向比较](evidence/design.md)。[Codex Designer](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)

Pillow 使用 HPND 许可，ReportLab 和 pypdf 使用 BSD 许可；可选的验证依赖为 PyMuPDF、NumPy、Playwright 和 Chromium。没有内嵌远程图片、字体文件或上述工具的源码。

[独立评审和终验记录](REVIEW.md)
