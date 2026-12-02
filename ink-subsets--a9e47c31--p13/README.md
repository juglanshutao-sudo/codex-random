# 套印工房 · Pullproof

把一幅图分解成可叠印的凸版。换一支墨，查看哪些形状需要保留，试着让海绿色的版向右偏移，再把同一比例、带十字标记的镜像母版印在 A4 纸上。

![套印工房桌面工作台，画面是一只立在潮间带的苍鹭，右侧是三支可更换的油墨](evidence/v3-desktop.png)

## 开始使用

下载整个项目目录，在目录里运行以下命令，然后在浏览器打开 `http://127.0.0.1:4113/`。Python 只负责提供静态文件，画图、分色、校样和保存均在浏览器本地执行。

```sh
python3 -m http.server 4113 --bind 127.0.0.1
```

1. 从自绘的 **Tidal heron** 开始，或用 **Import artwork** 导入 PNG、JPEG、WebP。单个文件上限 16 MiB，超过 1,000 px 的长边按比例缩小。
2. 在 **Ink rack** 选二、三或四色墨组。点击圆形色块更改一支墨，点击纸色更换纸张。悬停、聚焦或点选叠色格可查看组成和实际占比。
3. 在 **Plate drawer** 点选任一版。黑色是需要保留并着墨的凸部。**Plate** 显示成品朝向，以便对照彩色画面。
4. 选择 **Offset**，选中目标版，将 X 或 Y 设为 −32 至 +32 的整数像素。**Composite** 随时显示理想对位。导出的校样包含当前偏移，母版保持精确套准。
5. 在 **Export sheets** 设置画作长边 40–170 mm。**Download plate folio** 生成一个可离线重开的 HTML 文件，内嵌全套镜像雕刻母版。**Print all carving masters** 直接分页打印。选 A4 和 100% 比例，先实测每页 25 mm 校准条。需要继续调墨时使用 **Save editable project**，再次导入同一份 `.pullproof` 即可恢复。

可以直接检查[三页镜像母版 PDF](evidence/tidal-heron-folio.pdf)、[向右错开 12 px 的套印校样](evidence/tidal-heron-offset.png)或[对应的可编辑项目](evidence/tidal-heron-offset.pullproof)。示例印刷长边 145 mm。浏览器界面采用英文印刷术语，本说明按实际按钮名称编写。

## 如何分色

给每种油墨一个在白底上显示的 sRGB 滤色值。先按 sRGB 传递函数转入线性空间，对每个墨子集计算 `纸色 × 该子集各墨的透射率乘积`，再编码为屏幕 RGB。空集使用纸色。三支墨产生八个候选，四支墨产生十六个。透明源像素按透明度合成到所选纸色上，在 Oklab 中选择欧氏距离最近的候选。相同距离优先少用一支墨，余下并列按稳定的子集顺序处理。

某像素的子集包含第 i 支墨，其第 i 版就在此留下一个着墨点。错位从各版分别移动二值掩模，超出画布的部分裁掉，然后重算叠色。刻版导出时才水平镜像，所有版共用图幅、坐标、极性和套准十字。薄层的 RGB 模型用于试版形和试配色；实际墨的光谱、遮盖性、上墨量和纸的吸收仍需通过实物校样判断。工具只生成实体色块，没有模拟网点或雕刻刀宽。

## 验证与来源

```sh
node tests/math.cjs
python -m pip install playwright pillow pymupdf
python tests/browser.py --chromium /usr/bin/chromium --output /tmp/pullproof-check
sha256sum -c evidence/v3-sources.sha256
```

界面无需安装运行依赖。浏览器测试使用系统 Chromium，可用 `--chromium` 指定其他路径。实测使用 Chromium 156、Playwright 1.62、Pillow 13、PyMuPDF 1.26.6。测试从本地临时 HTTP 端口运行实际界面并检查下载、重新打开、打印分页、PDF 图像尺寸和手机布局。打印验证到 PDF 输出为止，没有声称物理打印实测。

- [工作流需求、四个设计方向、三种以上参照](docs/design.md) · [方向草图](evidence/design-directions.jpg)
- [V0–V3 验证与修复](docs/iterations.md) · [独立评审与复验](docs/review-p14.md) · [手机版截图](evidence/v3-mobile.png)
- `engine.js` 实现分色与错位，`art/tideline.js` 是原创可复现插画，`studio.js` 管理交互、真实输出和项目文件。源码和插画均在本项目完成，无第三方图像及字体文件。UI 使用设备字体回退。
- 本批负责人为 `/root/p13`，项目号 `20261201-a9e47c31-P13`。设计使用 [Codex Designer 原生分支](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native) 的设计、视觉盲审与验收方法，读取 design-methodology、wish-toolkit 和纸墨目录示例。浏览器实际由 Playwright Python API 驱动。

