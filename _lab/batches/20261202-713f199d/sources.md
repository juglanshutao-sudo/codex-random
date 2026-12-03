# 16 项交付的来源与许可证核查

2026-12-03 UTC，独立核查 /root/demand。检查了各项目入口、导入语句、样例、压缩容器、媒体生成程序与交付文件，并抽查上游版权原文。P07 随仓分发了 DejaVu Sans 的实际字形轮廓。P09、P10 的五张位图均从制作者的原始程序逐字节重建成功。P12 与 P16 的字体用于纸面或影像排字。各项目首要的外部归属见下表。

| 项目 | 实际分发的材料与可核对的出处 |
|---|---|
| P01 退水步长 | 暴雨区间、CSV 和两张 SVG 由本项目 Python 数值实验生成，SVG 使用通用 sans-serif。Clark 线性调蓄和离散递推分别引自技术手册及论文，文内已标注式号。[绘图源码](../../../reservoir-step--713f--p01/hydrograph.py) · [Szilágyi 原文](https://snr.unl.edu/szilagyi/PP17.pdf) |
| P02 一个坏测点 | 固定种子的 AR(1) 模拟提供观测值，CSV 和两幅 PNG 由本项目产生。Cressie–Hawkins 与 Matheron 估计量有学术出处；Matplotlib 用于另行重绘。[项目协议](../../../lag-contamination--713f--p02/protocol.md) · [GSTools 论文式 15、16](https://gmd.copernicus.org/articles/15/3161/2022/) |
| P03 褶皱罗盘 | NumPy 生成各组模拟站点、重抽样及复合旋转，Matplotlib 生成两图。PmagPy 的 91.2°、43.1° 校正算例用于数值核对，README 与协议均注明；交付表没有使用实地观测曲库。[原始校准脚本](../../../fold-compass--713f--p03/spike.py) · [PmagPy 原例](https://pmagpy.github.io/PmagPy-docs/documentation_notebooks/PmagPy_calculations.html) |
| P04 等容极限 | 热工输入网格、高精度参照、离散测量及 PNG 均可从本项目程序生成。EnergyPlus 和 ht 用于公式及特殊分支对照，未打包两者软件或数据。[模型说明](../../../capacity-limit--713f--p04/README.md) · [ht 逆流公式源码](https://ht.readthedocs.io/en/latest/_modules/ht/hx.html#effectiveness_from_NTU) |
| P05 重测哪一段 | 三份 SVX 手簿是本项目构造的测网、连通/歧义和非法指令样例。Groaning Cave 的工作记录用于佐证需求，核对未见真实洞穴的站点测量或馆图。工具依赖 Python 标准库。[样例](../../../traverse-witness--713f--p05/examples/lantern.svx) · [Survex 格式](https://survex.com/docs/manual/datafile.htm) |
| P06 判别式约化台 | 类表、约化证书和对照日志由整数算法计算。三元组 [1,2,3] 是标注的 SageMath 金样；Sage、PARI 与 Magma 的软件文件均未分发。[参照说明及取舍](../../../discriminant-desk--713f--p06/README.md) · [SageMath BinaryQF](https://doc.sagemath.org/html/en/reference/quadratic_forms/sage/quadratic_forms/binary_qf.html) |
| P07 轮廓对位 | Regular.ufo、Bold.ufo 中 B 的点笔数据逐项与 DejaVu Sans 2.37 对应两个字体一致，衍生的 GLIF 与打样图继承该字形来源。重建脚本和 Bitstream Vera 版权、商标及许可说明随附；修改后的样本字族名为 Correspondence Study。DejaVu 自身增补的公有领域说明应与基础字体的权利声明一起保存。许可文件后段关于 debian/* 的条款只适用于其中指明的包装文件。[随附字体许可](../../../glif-correspondence--713f--p07/samples/FONT-LICENSE.txt) · [重建脚本](../../../glif-correspondence--713f--p07/samples/rebuild.py) · [上游分项许可](https://dejavu-fonts.github.io/License.html) |
| P08 返始排练路书 | 三份 MusicXML 短谱由本项目构造。ds-coda.mxl 中的主谱与同名 XML 逐字节相同。music21 的八个小节索引是已注明来源的回归值，文件没有附外部曲库或录音。[例谱及参照](../../../score-awake--713f--p08/README.md) · [music21 measureMap](https://music21.org/music21docs/moduleReference/moduleRepeat.html#music21.repeat.Expander.measureMap) |
| P09 双面试印台 | Sounding Stations 矢量牌、角靶由项目代码绘制。灯塔和罗盘两份输入由 Pillow 的几何图形与 DejaVu Sans Regular/Bold 排字构成，制作者确认，独立重建比对两份文件完全相同。11 份交付 PDF 的字体资源均为未嵌入的标准字体名。预览 JPG 为交付印张缩略图。[图像生成及字体记录](../../../duplex-proof--713f--p09/docs/art-source/README.md) · [DejaVu 许可](https://dejavu-fonts.github.io/License.html) |
| P10 隔石跳棋 | 三张 WebP 由固定种子 154、木纹函数及卵石法线明暗生成，重建完全相同。示例残局来自本项目自局搜索，PNG 为本页截图。Kōnane 的传统规则和棋具材质分别引用 GamesCrafters、LetsKonane 和 Bishop Museum。核对未见馆藏照片进入素材。[项目设计](../../../gap-jump--713f--p10/README.md) · [规则对照](https://gamescrafters.berkeley.edu/games.php?game=konane) · [Bishop Museum](https://blog.bishopmuseum.org/culture/pohaku-of-hawaii/) |
| P11 粉孔转印图版 | art.js 给出三种蛾稿的原始贝塞尔笔路，各制版和印样 SVG 由程序产生，网页只需本地脚本与系统字体。博物馆资料解释针孔转印的技法。没有引入馆藏描摹、红外图或外部音源。[原创稿](../../../powder-cartoon--713f--p11/art.js) · [National Gallery 工艺条目](https://www.nationalgallery.org.uk/paintings/glossary/pouncing) |
| P12 线轴幻盘 | 六幅本地 SVG 和三幕文案生成纸盘、照片式合成画面与 MP4。视频为 H.264、无音轨。盘面字体 Noto Sans/Serif CJK 使用 OFL-1.1，成片另用系统 URW Bookman Light Italic，其上游为 AGPL-3 附 PostScript/PDF 字体例外。PDF 字体表为空，输出保留绘制字形；片内为渲染像素。两根绳的装配方法引用馆方资料。[制作程序](../../../twine-disc--713f--p12/atelier.py) · [Noto Sans](https://github.com/notofonts/noto-cjk/blob/main/Sans/LICENSE) · [Noto Serif](https://github.com/notofonts/noto-cjk/blob/main/Serif/LICENSE) · [URW 许可](https://raw.githubusercontent.com/ArtifexSoftware/urw-base35-fonts/master/LICENSE) |
| P13 变格定弦谱台 | 《风口的回声》《桥下的低音》是本项目编写的短句。四份 MusicXML、排练页和两份 WAV 由代码输出；WAV 将实音转换为四个正弦谐波并施加包络，没有录音采样或 SoundFont。W3C、Sammik 与 Noguchi 提供格式或功能参照。[音频与乐谱生成器](../../../open-string-atlas--713f--p13/export.py) · [W3C string 元素](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/string/) |
| P14 整数格换基账本 | 三份方程样本及换基证书使用短整数数组。SymPy 1.14.0 在制作者机器上对照 300 个矩阵，发布的 CLI 和验证器使用 Python 标准库。Sage、FLINT 为技术参照。[项目的对照记录](../../../unimodular-ledger--713f--p14/research.md) · [SymPy 1.14.0 许可](https://github.com/sympy/sympy/blob/1.14.0/LICENSE) |
| P15 禁模式排列工坊 | 测试引入了 SageMath 的四阶 132 避免类 14 个数值排列，另将 Permuta 的零基出现示例转为一基，均有明确来源。统计与证书是项目程序的输出，无预计算外部数据库。Python 标准库运行。[样例对应说明](../../../forbidden-orders--713f--p15/evidence/research.md) · [SageMath](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/permutation.html) · [Permuta](https://pypi.org/project/permuta/) |
| P16 最后一块版 | artwork.py 定义鹭、水草和河汊的动作与刻层，数字试样、版次、镜像刀单及图册由本项目生成。示例目标的 22,600 个像素与缩小后的原创刻层能逐一对应。图册使用由 Pillow 栅格化的 Noto Sans/Serif CJK，PDF 中没有字体程序。Christine Koch 的作品记录用于减版工艺对照。[原画程序](../../../last-block--713f--p16/artwork.py) · [工艺原文](https://christinekoch.com/reduction-linocut-prints/) · [Noto Serif 许可](https://github.com/notofonts/noto-cjk/blob/main/Serif/LICENSE) |

## 制作工具的许可范围

- P02、P03、P04 的科研图由 Matplotlib 制作。P03、P07、P12、P16 的数值功能用到 NumPy；P07 另用 SciPy、fontTools。核对到的是导入/安装依赖。项目树里没有这些库的源码或二进制发行包。[Matplotlib 及随库材料](https://matplotlib.org/stable/project/license.html) · [NumPy，BSD-3-Clause](https://numpy.org/doc/stable/license.html) · [SciPy，BSD-3-Clause](https://github.com/scipy/scipy/blob/main/LICENSE.txt) · [fontTools，MIT](https://github.com/fonttools/fonttools/blob/main/LICENSE)
- P09 制 PDF 用 ReportLab，制图用 Pillow；P12/P16 的制作流程也使用 Pillow。P09 和 P12 用 PyMuPDF 读取或检验输出，PyMuPDF 提供 AGPL 与商业两种许可。P12 调用本机 Inkscape、Poppler 和 FFmpeg 生成纸张和视频。FFmpeg 的实际许可取决于构建选项，交付内仅有生成的视频。部分交互项目调用独立安装的 Playwright 和 Chromium 取得操作证据。[ReportLab FAQ](https://docs.reportlab.com/developerfaqs/) · [Pillow，MIT-CMU](https://pillow.readthedocs.io/en/stable/about.html#license) · [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright) · [FFmpeg](https://ffmpeg.org/legal.html) · [Playwright，Apache-2.0](https://github.com/microsoft/playwright-python/blob/main/LICENSE)
- 在仓库根和本批 16 个项目目录中，没有发现授予本批原创软件和美术统一开放许可的声明。第三方字体附带的许可只覆盖其指定材料。发布目录的可访问性与原创代码/图像的再分发授权应分别理解。[GitHub 对无许可证仓库的说明](https://choosealicense.com/no-permission/)

## 位图复核

两套生成程序均在空目录运行，产出的五个文件经 cmp 验证与实际交付逐字节相等。P09 生成器 SHA-256 为 83cca236a8de1014fac156f2a98618d7bdeefe38f75afa4b3909ee8fc824b4f2。P10 生成器校验值为 114486afa613b168a7d912bb223d19c74a98216d99f47f098b90f7943b455292。

| 文件 | 交付件与重建件的 SHA-256 |
|---|---|
| P09 needle.png | 3091b89070676d18dd51de02e3aba893b34c5ab359336e2bdc542a2a7cbe33dc |
| P09 return.jpg | 3230fe9cc5d287c1fc8dca9f66619d1b9e0c294cbbdb279281f1b00fa0bebc1b |
| P10 black.webp | facb265c11ea5b2ffd1dba40b69b919780e8f327f9bbbf0a7ff3386b1d2863ac |
| P10 white.webp | 576f0917ac223ebb640e7136756ccaa69048fb21390bd7727f4af6be5ae17f46 |
| P10 wood.webp | e4c1fb5a95b94e119e3a36b1f44f9cc87416b29ea7b2fe4cd658c103e7d1d519 |

交付目录另外保留了[棋子和木纹的生成程序](../../../gap-jump--713f--p10/assets/generate.py)。该副本接受新的输出目录；其 SHA-256 为 `32ef433494650878aaa363ff5bcf1e1a007cf231ed61ff1f75c22377c58f3bae`。使用 `python3 assets/generate.py /tmp/new-konanepieces` 在空目录重建后，上述三个 WebP 散列均与交付件相同。
