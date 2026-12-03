# 镜鼓放映所 · Mirror Reel

一只赤狐在月夜林间循环奔跑。观看画面取自棱镜鼓的反射光线。拖动转角、改变观看方位，能看到哪一面镜子正把哪一格画带送进视野。纸上狐狸朝左，镜中朝右。

![12 面镜鼓与原创动画的运行画面](evidence/desktop.png)

## 打开放映所

在本目录运行下列命令，再打开 http://127.0.0.1:8316 。放映端只用本地 HTML、CSS、Canvas 与 SVG，无需安装运行库。

```sh
python3 -m http.server 8316 --bind 127.0.0.1
```

1. 点击「放映」。默认 12 幅、每分钟 30 转，每秒过镜 6 格。「上一格／下一格」会停在完整画格的中央。
2. 拖动转角或观察方位。朱色箭头是图案至镜面的光，蓝色虚线箭头是镜面至眼睛的光。双斜杠标出截短的观察距离，眼睛实际距轴心为外带半径的 3 倍。选择画带上的左向印样，可与镜中朝右的图像比较。
3. 换成「方向校准片」检查不对称箭头与号码。换 8、12 或 16 面时，原画依新节距重新采样。可选择素纸景片、反转与慢速放映。键盘 Tab 能遍历控件，方向键可调滑杆，按钮响应空格和回车。
4. 选择 100、120、140 或 160 mm 内径，分别下载「画带与镜柱」和「等比定位底图」两页 A4 横向 SVG。打印时选 A4 横向、无页边距、100% 实际大小，关闭「适应页面」和「缩小超大页面」。每份 SVG 的预览应为一页。如果仍出现第二页，先在支持页面样式的浏览器中按上述设置另存为单页 A4 PDF，再用 PDF 阅读器以实际大小试印。用直尺量取纸上的 50 mm 标尺，量准后再裁切。沿外缘裁两段画带，接成环，让印面朝内。中央条在格线处折成正多边形，贴上朝外的小镜片。镜面中心对准外带对应格的中心。两个画带粘舌各 6 mm，不计入有效周长。把组好的纸环与棱柱分别放在底图的外圆和内多边形上，使同号标志落在同一径线，再固定轴心。
5. 打开「模拟画带装偏」，尝试把外带偏移半格以上。镜面保持原位，命中画格可能跳到相邻格。界面换算出纠偏方向和应沿外缘移动的毫米数。选择「对齐中心」即可恢复。

[默认画带与镜柱](evidence/print-120mm.svg) · [120 mm 装配定位底图](evidence/jig-120mm.svg) · [手机画面](evidence/mobile.png) · [校准模式](evidence/calibration.png)

## 光路与影片

外画带半径为 R，镜柱内切圆半径 a=R/2。格宽 2πR/N，单个平面镜宽 2a tan(π/N)。每条视线从观察点出发，遍历正对视线的有限镜边，取最近交点，按 r=d−2(d·n)n 反射。延长反射线与外画带圆相交，依命中圆周角决定画格与横坐标。水平线束的 354 个采样列共同构成银幕动作。正好打在镜角上时选较小下标的有效镜面。原画画带在打印时逐格水平翻转。

狐狸的后腿、前腿、尾部和头部有各自的运动相位，四肢交叉、起跳、伸展和着地组成一次循环。林地、月亮与树影组成独立景片。所有图案均为本项目原创矢量几何，未使用馆藏影像、第三方图片或字库文件。

模型取高于外鼓近缘的单眼水平截面，省略人的双眼视差、镜缝厚度、垂直透视、表面反射率与轴承误差。地图标明中央射线，画面左右还可能同时命中相邻镜面。没有制作实体样机，实际打印尺寸、装配误差和观测高度需在实物上核对。

## 设计与参照

[四份布局草图](evidence/design-studies.png)比较了双栏放映台、角度校准仪、剧场拱门与裁纸排版台。选择第一种，让原创动作和反射光路同屏，在手机上把光路移到画面下方。

- 科学博物馆集团的 1877 年器物说明讲解了中央镜环如何逐格反射图像。本作据此计算实际命中与水平采样，采用自定尺寸和简化截面。[Le Praxinoscope](https://collection.sciencemuseumgroup.org.uk/objects/co8210894/le-praxinoscope)
- 馆藏独立马戏景片启发了静止的月夜林地。原画和景片可单独替换。在线景片作静止合成，图版提供运动带与镜柱条。[Coloured Backdrop Card](https://collection.sciencemuseumgroup.org.uk/objects/co8233514/coloured-backdrop-card-for-praxinoscope)
- 馆方记录一件实物的画带为 54 × 656 mm。可换带与真实物理单位成为输出要求，本作折条根据所选尺寸重算，未复刻原件。[Praxinoscope with Seven Coloured Advertisements](https://collection.sciencemuseumgroup.org.uk/objects/co18316/praxinoscope-with-seven-coloured-advertisements)

## 版本和复验

V0 先冻结最易失败的假设：12 面时，正向转一圈中央视线应依序对准 12 个同号画格，转角离开公共顶点时镜面和画格一致，视线向右应提高镜中采样横坐标。失败则重新建立坐标约定。独立 Python 小算例对 3,588 个非顶点角度及 12 个中心完成检验。[原始输出](evidence/v0-result.txt)

V1 完成三种棱柱、两类原画、两幅景片、观察方位、按角度取样的实际放映和 A4 折条输出。源码中 `optics.js` 负责有限镜面的命中，`drawing.js` 共享原画与物理图版，`studio.js` 产生观测影像和光路图。

```sh
python3 evidence/v0-probe.py
node test.cjs --sample
# 可选浏览器回归，依赖 Python Playwright 和 Chromium
python3 evidence/browser-check.py
```

Node 测试覆盖 1,620 条射线、108 个画格中心、三种面数、四种内径、三个观察方向、镜角临界和红狐／箭头印刷翻转。浏览器实测正常 HTTP 入口、播放暂停、正向逐格、跨缝、观察方位、下载，以及 390 px 手机横向边界。浏览器管理策略拦截 file URL，验证使用环回 HTTP。[测试记录](evidence/v1-results.txt)

### V2 评审修正

[独立评审](docs/reviews/visual-v1.md)指出光线在零角度重合、手机图内数字过小、印刷方向和裁折线含混。V2 增加实线和虚线箭头、距离断点、固定字号的光路图例，将画带直接显示为印刷方向，并改为与作品一致的中文装配图。校准箭头与素纸景片现在各有准确的画面说明。[检查结果](evidence/v2-results.txt) · [V2 完整运行源码与检查脚本](evidence/v2-source.tar.gz)

在空目录解开 V2 快照，然后运行 `sha256sum -c evidence/v2-sha256.txt`、`node test.cjs --sample`、`python3 evidence/browser-check.py` 即可单独复验当时版本。

### V3 装配与纠偏

新增等比底图，随所选内径和面数生成轴心十字、同号的画格与镜面中心径线、外圆与实际棱柱轮廓。画带面朝内，镜柱面朝外，展开时两带的编号方向相反。默认 120 mm、12 面时，镜面至轴心 30 mm，相邻径线间隔 30°。模拟将外带逆时针移 0.60 格，鼓边弧长偏移 18.85 mm；当 1 号镜面正对观察者时，中央视线会读到 2 号画格。调整只改变画带的角位置，镜面反射定律照常成立。[实测纠偏画面](evidence/registration-demo.png)

```sh
node test.cjs --sample
python3 evidence/browser-check.py
# 检查实际下载与 PDF 中的标尺，额外使用 Python PyMuPDF
python3 evidence/assembly-check.py
```

测试覆盖 324 个装配偏角，包含正负半格边界。两端组合（8 面 × 160 mm 和 16 面 × 100 mm）的画带和定位底图，分别通过浏览器实际下载并逐张输出为一页 A4。四页 PDF 内的 50 mm 标尺换算为 50.021 mm。小屏验证范围为 320–390 px，另检查了响应式布局的断点。实体装配精度仍待实测。[V3 原始检查](evidence/v3-results.txt) · [最大底图](evidence/proof-jig-8x160.png) · [最小画带](evidence/proof-strip-16x100.png)


### V4 单页打印比例

两种独立 SVG 都内嵌 A4 横向、零页边距的页面规则。V3 原始终审使用 10 mm 浏览器页边距时，四份下载都成为两页，标尺缩至 46.789 mm。V4 对同一组下载分别指定 0 和 10 mm 页边距，八份 PDF 均为一页，标尺均为 50.021 mm。此项验证检查 Chromium 生成的 PDF，实体打印仍需测量标尺。[修正前的八次实测](evidence/v4-before.txt) · [修正后的八次实测](evidence/v4-after.txt) · [独立终审记录](docs/reviews/visual-final.md)

在本目录运行 `python3 evidence/print-scale.py` 可重新下载两个尺寸极值的画带与定位图，以两种页边距分别打印为 PDF 并从矢量路径测量标尺。测试使用 Python Playwright、PyMuPDF 和 Chromium。
