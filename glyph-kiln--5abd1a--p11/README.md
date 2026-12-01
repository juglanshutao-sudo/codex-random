# Glyph Kiln · 字形印版工作室

用四种字形、一组二维替换规则和一个种子制作三色套印海报。更改规则会改变大块与细部的分布，更改种子会在同一结构上重排角度与用墨。每张 SVG 都携带生成它的配方，作者可以把版样交给另一位设计者继续编辑。

![工作室实机截图](evidence/final/desktop.png)

## 启动与第一张印版

项目没有构建步骤、运行库下载、外部字体或服务账户。将目录放到任意静态 HTTP 服务器，或在本目录运行以下命令并打开 <http://localhost:8000>。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

1. 在 **Starting edition** 选取 Signal Bloom、Night Transit 或 Tidal Score。先固定 **Edition seed**，在 0 到 4 之间切换 **Substitution passes**，观察同一区域如何分裂。用种子旁的洗牌键制作另一版。
2. 切到 **Rule editor**。例如在 Signal Bloom 中把 A 的规则改成 `ac/d.`，在 **Starting grid** 填入 `AAAA/bcda`，点击 **Apply rules**。第一排会替换出弧线、四分之一圆、阶梯与留白。小写终端会保留大块。错误输入会给出具体行形要求，并保留最近的有效版样。
3. 选择 **Ink set**。在版样下方选择 01、02 或 03 预览单色，再选 **Composite** 查看组合。右侧 **Film positives** 的三幅小样分别下载同一版面尺寸的黑色透明底胶片 SVG，每张都带四个共同的套准标记。
4. **Export print** 下载有纸层和三个命名墨层的 360 × 258 mm SVG。**Open print** 可打开成品、单色胶片或配方 JSON，恢复完整作品。浏览器在本地保存最近一次应用的配方。规则草稿可以跨面板保留，重新载入网页或打开另一件作品后以已应用的配方为准。

可直接在工作室打开 [Signal Bloom 成品](examples/signal-bloom.svg)、[第二色胶片](examples/signal-bloom-ink-2.svg)、[Night Transit 配方](examples/night-transit.json)和[Tidal Score 配方](examples/tidal-score.json)。[手机实机截图](evidence/final/mobile.png) · [规则编辑与单色预览](evidence/final/rule-editor-ink.png)。

## 文法与复刻

| 输入 | 语义 |
| --- | --- |
| 起始网格 | 两行四列，由斜杠分行。每种大写字形有一条两行两列的替换规则。 |
| A、B、C、D | 剩余次数大于零时，以对应四个子格替换；到达最后一层时分别印弧线、条纹、四分之一圆、阶梯。 |
| a、b、c、d、. | 小写字形立即落印，点保留纸色。每个子格占父格边长的一半。 |
| 种子 | 0 到 999999 的整数。由种子与节点路径固定选择 90° 旋转以及前景、背景配色。 |
| 格点 | 第 d 轮以 2^d 作为初始格边长，叶格原点和边长均为整数，最大为 2048 个叶格。 |

墨层按最终着墨区域分离。字形与其方块补集使用相同的向量路径，补集以偶奇填充规则计算。透明胶片中，标题与页脚属于第一色，每个色标属于对应墨色，四处套准标记在三张胶片上重合。普通 SVG 编辑器可以调整导出的路径；工作室重开时只读取配方并重新生成，外部路径手工修改不会写回配方。标题使用 SVG 文本和系统衬线字体，跨机器可复刻几何与配方，字面外观依赖查看器字体。

## 设计与参照

本项目服务于希望制作可复刻系列版画的作者。价值来自艺术表达、编辑手感和可交付的分色文件。项目负责人为 P11，当前目录为 `glyph-kiln--5abd1a--p11`。

| 候选方向 | 构图、材质与操作隐喻 | 选择依据 |
| --- | --- | --- |
| 丝网印刷台 | 浅色点阵台面，大幅纸张，炭黑工具栏，薄边框，墨色集中在版样 | 选用。纸、墨、预览和输出可对应到同一位置与尺寸。 |
| 照相暗房 | 黑边底片接触表，全屏负片与垂直曝光控制 | 适合胶片检查，编辑正色版样时层次较弱。 |
| 活字样本册 | 竖向衬线目录，多页留白，逐字阅读替换过程 | 适合文法教学，首屏难以同时看到参数变化与成品。 |
| 马赛克墙 | 满屏彩色拼块，规则就在被点选的格内编辑 | 空间编辑直接，小屏覆盖控件会遮挡邻格。 |

对照于 2026-12-01 UTC 阅读。所有图形、配色、示例、矢量标记和应用实现均为本项目原创。无第三方素材打包。

| 参照及核查范围 | 对照能力、实现与差距 |
| --- | --- |
| Daniel Shiffman 的《The Nature of Code》第 8 章，阅读 L-system 的公理、规则、代际替换与代码范例。[章节](https://natureofcode.com/fractals/#l-systems) | 采用可追踪的符号替换思路，改为二维整数格、受限深度和提前终止符。项目只覆盖四字形、二乘二规则，不提供通用 L-system 语言。 |
| p5.js，阅读 randomSeed 的可复现语义及参数说明。[官方参考](https://p5js.org/reference/p5/randomSeed/) | 工作室将种子与格点路径绑定，几何结构固定时可重现取向与色对。独立测试比较相同配方的逐字节输出与变种的结构。应用没有引入 p5.js，也没有兼容它的随机序列。 |
| Inkscape，阅读对象分组、导出多种格式的文档，并用本机 Inkscape 1.4 光栅化最终 SVG。[分组](https://inkscape-manuals.readthedocs.io/en/latest/grouping.html) · [导出](https://inkscape-manuals.readthedocs.io/en/latest/export-other-formats.html) | 导出原生 SVG 图层和可独立输出的胶片，实际检验套准、透明度与镂空关系。通用路径编辑、设备色彩管理与实物印样属于外部软件和工艺环节。 |

## 阶段与验证

| 阶段 | 实际变化和证据 |
| --- | --- |
| V0 | 先用手工可验的替换式检查提前终止的大小格同时铺满整数板面。五种深度的覆盖数为 1、4、16、64、256，未出现重叠。[探针](tests/probe.cjs) · [原始输出](evidence/v0.txt) |
| V1 | 实现文法、种子、三套墨、按墨层预览、完整 SVG 下载和配方重开。Chromium 桌面与触屏实际操作通过。[V1 记录](evidence/v1/browser.json) · [截图](evidence/v1/desktop.png) |
| V2 | 独立评审复现 30 个 W 遮住色标、跨面板修改参数后丢失未应用草稿。修复 SVG 面宽和草稿同步时机。独立实测标题右缘从 790.89 降至 590.14，色标起点为 625。重新导出和跨上下文重开后文件逐字节相同。[评审记录](../_lab/batches/20261201-5abd1a/reviews/p11-product.md) · [V2 复验](evidence/v2/browser.json) |
| V3 | 从组合预览深化到独立可打印胶片，每色有实际缩略样、透明背景、黑色路径、共同套准标记和整套可重开的配方。Inkscape 按 720 × 516 像素渲染，在图案区逐像素检验 194878 个非抗锯齿边缘像素，发现 0 个意外重叠和 0 个色差；另有 9922 个边缘样本未纳入精确比色。[光栅比对](evidence/final/film-comparison.json) · [完整浏览器流程](evidence/final/browser.json) · [运行文件摘要](evidence/final/sha256.txt) |

浏览器证据来自 Chromium 156.0.8078.79，桌面视口 1440 × 950、手机视口 390 × 844。已在资源加载后切断浏览器网络并操作编辑、导出、重开胶片。另覆盖非法输入、混合尺度、零替换、纯留白、最大展开、种子变更、XML 转义以及保存恢复。实物制版、墨水叠印、公差与打印驱动缩放尚未做物理验证。

开发者可在本目录复验。程序本身仅需要现代浏览器。测试使用 Node 24.22.3、Python 3.12.14、Playwright 1.62.0、Chromium、Pillow 13 和 Inkscape 1.4。浏览器测试可用环境变量 `CHROMIUM` 指定可执行文件。

```sh
node tests/probe.cjs
node tests/engine.cjs
python tests/browser.py /tmp/glyph-kiln-check
python tests/films.py
sha256sum -c evidence/final/sha256.txt
```

验证入口包括 [SVG/文法引擎](engine.js)、[浏览器工作流程](tests/browser.py)、[独立光栅比对程序](tests/films.py) 与 [引擎测试输出](evidence/engine.txt)。
