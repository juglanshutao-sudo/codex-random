# 数据、图形与软件来源

本页覆盖批次 `20261202-05fda3b412` 的 16 个项目。逐项核对了 README，并抽查示例、作图脚本、输入文件、依赖清单和随附的许可原文。P16 对应《共闩九连环》。项目自产的图表可以包含外部测量值；重新作图时，数据出处仍须保留。

## 六个实用项目的样本与许可

| 项目 | 随项目提供的材料及来源 | 已记录的使用条件 |
| --- | --- | --- |
| [P05 错打复核台](../../../punch-verdict--05fda3--p05/README.md) | EXTRA、ORDER 两例的站码顺序取自 Edmonton Overlanders Orienteering Club 的 SPORTident 教学。卡号、时间、组别、赛道名、裁判附注和其余八组站码属于项目编写的演练。A/B 分线的人工复核情境参考 Orienteering ACT 手册。 | 教学网页未标明开放许可。项目仅摘取两组事实性站码，未附网页图文或真实选手信息。项目明确将自编演练数据置于 CC0 1.0，适用范围见[样本声明](../../../punch-verdict--05fda3--p05/examples/SOURCES.md)。 |
| [P06 纸样反求色版](../../../ink-inverse--05fda3--p06/README.md) | `patches.csv` 是 ANSI CGATS 与 GRACoL Committee 的 TR 006-2007 特性数据节选，保留 Y=K=0 的 C/M 组合与原记录 ID。海图、版片和复测条由项目脚本绘制。演示复测读数为合成值。另以 Sharma、Wu、Dalal 发表的一组色差数值校验算法。[检验出处](../../../ink-inverse--05fda3--p06/docs/evidence/README.md) | 版权声明为 © 2007 NPES。原表允许分发派生作品，要求注明技术报告来源。Debian 对 `TR00*ti3` 标注 Zlib，要求保留声明、标出改动和如实说明来源。本批保留报告编号、截取规则和随附声明。该表描述标准印刷条件，项目未取得本地工作室的实测色卡。[数据说明](../../../ink-inverse--05fda3--p06/examples/tr006/SOURCE.md) · [Debian 声明](../../../ink-inverse--05fda3--p06/examples/tr006/Debian-copyright.txt) |
| [P07 砂锥测点复核](../../../cone-density--05fda3--p07/README.md) | `examples/sddot.json` 摘取 South Dakota Department of Transportation《2024 Materials Manual》SD 105 两张已填 DOT-41 的数字，对应 PDF 第 182、183 页。用于关联的设备标识及其他教学批次由项目构造。DPWH 的表格只作流程参照。 | 项目在 README 中标明出处和缺失栏位。原手册未标明开放许可，此处仅列数字，没有收录页面版式、图像或整本手册。[数字输入](../../../cone-density--05fda3--p07/examples/sddot.json) · [SD 105 算例](https://dot.sd.gov/media/23qptrdf/2024-sddot-materials-manual.pdf#page=182) |
| [P08 踏板配系编译](../../../treadle-cover--05fda3--p08/README.md) | Tim 的踏板算例提供 8 综框 × 14 踏板的原绑法、缩减列及对应关系。演示 WIF 自行规定完整的穿综与投梭；小反例和练习织样为项目构造。WIF 1.1 规范用于识别文件字段。 | Tim 的网页未标明开放许可，项目转录可以复算的数字，另行生成 WIF、绑绳表和脚谱。网页截图、文字与插图未收入。[样本说明](../../../treadle-cover--05fda3--p08/examples/README.md) · [Tim 原算例](https://www.cs.earlham.edu/~timm/treadle/example3.html) |
| [P09 里程平整度](../../../profile-quartercar--05fda3--p09/README.md) | 参照断面 `profile_1.txt` 来自 Michal Šorel、Filip Šroubek 的 `michalsorel/iri`，固定提交 `dcd1e58df7e34f42684978efc884f42320df92eb`。断面有 2,177 个位置、间距 0.25 m。项目另造双轮轨迹、断链和突起以检验工作流。 | 上游 MIT 声明署名 © 2023 Michal Šorel, Filip Šroubek，分发副本或实质部分须保留版权与许可通知。随包断面和 LICENSE 的 Git blob 均与该固定版本相同。上游未提供地点、设备或日期，镜像轨迹属于计算验证。[来源](../../../profile-quartercar--05fda3--p09/examples/reference/SOURCE.md) · [随附 MIT 声明](../../../profile-quartercar--05fda3--p09/examples/reference/LICENSE) |
| [P10 掩星弦册](../../../occultation-chords--05fda3--p10/README.md) | Chariklo 站位锚点、接触时刻与误差取自 SORA 的 Occultation Class 教程。Hakos 的 400 帧使用固定提交 `63a1b2df3db2f54fc2b5c7f555aa03936446b716` 的示教光变时刻。其通量恒为 1，教程接触误差曾放大。镜像算例、筛选模型、弦图与包络由本项目构造或计算。 | 上游仓库 MIT 声明署名 © 2021 SORA team，须保留版权和许可通知。抽查固定版本的 400 行输入，其 SHA-256 与项目记录一致；随附许可正文与上游按空白归一后一致。项目未提供另行针对原始观测者的数据授权或原始测光复核。[逐字段来源](../../../occultation-chords--05fda3--p10/examples/SOURCES.md) · [随附 MIT 声明](../../../occultation-chords--05fda3--p10/examples/SORA-LICENSE.txt) |

## 科学试验、游戏与机构题的制作材料

| 项目 | 输入或图形从何而来 | 原理与制作线索 |
| --- | --- | --- |
| [P01 错格积分](../../../alias-quadrature--05fda3--p01/README.md) | 自编有限频谱与采样条件，误差表由程序计算，教学图由脚本重画。 | Trefethen、Weideman 和 L’Ecuyer 等文献用于核对梯形求积混叠与平移误差。[文献](../../../alias-quadrature--05fda3--p01/DESIGN.md) · [绘图](../../../alias-quadrature--05fda3--p01/examples/plot_demo.py) |
| [P02 孔数反推](../../../hole-census--05fda3--p02/README.md) | 项目自编整格轮廓、坐标与点阵，图由同一组可重算坐标绘制。 | Beck–Robins、Ahn–Douglas、Dubeau–Labbé 用于核对格点公式和边界条件。[文献](../../../hole-census--05fda3--p02/DESIGN.md) · [绘图](../../../hole-census--05fda3--p02/make_figure.py) |
| [P03 截圆的可辨识边界](../../../section-urn--05fda3--p03/README.md) | 截圆、小样本重复、粒径恢复表和图均由给定半径档的模拟产生，单位由使用者保持一致。 | Reppel 等、GrainSizeTools 手册与 Depriester、Kubler 论文提供切片偏倚和反演方法参照。[文献](../../../section-urn--05fda3--p03/DESIGN.md) · [设计试验绘图](../../../section-urn--05fda3--p03/design_figure.py) |
| [P04 圆窗里的点](../../../window-grain--05fda3--p04/README.md) | NumPy 由种子生成抖动格点、同总数随机点与窗心，程序计算图表中的点数方差。 | Torquato、Stillinger、Klatt、Kim 等关于涨落和观察窗的论文提供假设与比较指标。[文献](../../../window-grain--05fda3--p04/DESIGN.md) · [生成程序](../../../window-grain--05fda3--p04/window_grain.py) |
| [P11 废法成墙](../../../statute-rubble--05fda3--p11/README.md) | 三卷棋盘、规则文字及木刻风棋件由项目创作，八张 PNG 可从随包绘制脚本重制。 | Baba Is You、PuzzleScript 及可解性研究用于比较规则机制。[设计参照](../../../statute-rubble--05fda3--p11/DESIGN.md) · [棋件绘制](../../../statute-rubble--05fda3--p11/scripts/draw.py) |
| [P12 两盏灯的纸戏](../../../hinge-shadows--05fda3--p12/README.md) | 本地剧本与折片多边形生成三场投影、折线和 A4 纸样，SVG 可由同一几何重新制作。 | 纸影、雕塑投影及纸构造研究用于设计几何约束。[研究参照](../../../hinge-shadows--05fda3--p12/DESIGN.md) · [纸样生成器](../../../hinge-shadows--05fda3--p12/patterns/make.mjs) |
| [P13 方言失物处](../../../dialect-locker--05fda3--p13/README.md) | 三案词表、地方、规则均为教学虚构，三件物证 SVG 为项目绘制。 | 比较语言学方法、SCA² 与语言学奥赛用于设计教学结构。[参照](../../../dialect-locker--05fda3--p13/DESIGN.md) · [物证图](../../../dialect-locker--05fda3--p13/art/) |
| [P14 余字回信](../../../remainder-letter--05fda3--p14/README.md) | 三篇底稿、作者读法与三枚邮票插画为项目原创，题库和印样绘制代码随包。 | 擦除诗、Tom Phillips、Austin Kleon 及交织串研究用作形式参照。[参照](../../../remainder-letter--05fda3--p14/DESIGN.md) · [邮票绘制](../../../remainder-letter--05fda3--p14/stamp.js) |
| [P15 绳图修复师](../../../peg-isotopy--05fda3--p15/README.md) | 三张原创钉板摹本、三角片移形关卡及走法证书，以本地几何和脚本呈现。 | MathWorld、Knot Atlas 和 KnotPlot 提供动作定义、交点标记及展示参照。[参照](../../../peg-isotopy--05fda3--p15/DESIGN.md) · [题板](../../../peg-isotopy--05fda3--p15/levels.js) |
| [P16 共闩九连环](../../../linked-ring-latches--05fda3--p16/README.md) | 项目自编跨排接线、六组首版机关及新增的长架和奇偶约束反例，最短拉杆序列与不可达闭包由本地程序生成。 | 中国环及格雷序参照 Storer，最短搜索与抽象下界参照 Hart、Nilsson、Raphael 等研究。[参照](../../../linked-ring-latches--05fda3--p16/DESIGN.md) · [接线样本](../../../linked-ring-latches--05fda3--p16/examples/) |

## 安装依赖、字体与署名范围

- **科学计算。** 本机安装的 NumPy 2.3.5、SciPy 1.17.0 主项目采用 BSD 3-Clause，二进制发行包另含其内置组件的声明。P03、P04、P06、P09 使用这两种包，P10 使用 NumPy。P04 固定三个包的确切版本，其余清单给出最低版本。[P03](../../../section-urn--05fda3--p03/requirements.txt) · [P04](../../../window-grain--05fda3--p04/requirements.txt) · [P06](../../../ink-inverse--05fda3--p06/requirements.txt) · [P09](../../../profile-quartercar--05fda3--p09/requirements.txt) · [P10](../../../occultation-chords--05fda3--p10/requirements.txt)
- **绘图。** 本机 Matplotlib 3.10.8 采用 Matplotlib 自身的许可协议。P04、P10 使用它输出图形；重画 P01、P02、P03 教学图或复跑 P09 上游对照也会用到它。P06 出片和 P11 棋件重绘使用 Pillow，本机 13.0.0 发行包标示为 MIT-CMU。[Matplotlib 许可](https://matplotlib.org/stable/project/license.html) · [Pillow 许可](https://pillow.readthedocs.io/en/stable/about.html#license)
- **浏览器和本机字型。** P11–P15 以原生网页运行，浏览器测试使用 Python Playwright（本机 1.62.0，Apache-2.0）和系统 Chromium。抽查的 16 个目录没有随包分发字体二进制。P06 的海图和联系样张以系统 DejaVu Sans Mono、Liberation Serif 绘字；前者的基础字型采用 Bitstream Vera 许可，DejaVu 改动为公有领域，后者采用 SIL OFL 1.1。重制需安装相应字型并核对脚本路径，浏览页面时会按设备回退。[P06 作图脚本](../../../ink-inverse--05fda3--p06/scripts/make_art.py) · [DejaVu](https://dejavu-fonts.github.io/License.html) · [Liberation](https://github.com/liberationfonts/liberation-fonts/blob/main/LICENSE)
- **原创材料的再利用。** 上表的“原创”记录作者自述或随包生成方式。除 P05 明示 CC0 的演练数据外，本次抽核未见覆盖这 16 个作品原创代码、插画及文字的统一开放许可证，也未见各项目对这些内容另作普遍再许可。前列三个外来许可文本各自覆盖对应的引入材料。研究论文、软件手册、游戏和艺术作品的链接说明方法来源；其正文、图片和商标仍应按各自权利条件使用。
