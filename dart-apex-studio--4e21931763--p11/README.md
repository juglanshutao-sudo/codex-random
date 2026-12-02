# 省道搬家 · Dart Atlas

供打版学习者和独立制版者使用的一片式净样工作台。沿衣片边线选一个新切口，腰省围绕真实胸点合拢。图中保留原样对照，可改胸点、原省量、退省尖和曲线轮廓，下载可重开的工程、毫米 SVG 或 A4 拼页纸样。

**体验**　用现代浏览器打开 [工作室](index.html)。本机也可运行 `python -m http.server 8011`，访问 `http://localhost:8011/`。离线运行，无外部字体或运行依赖。

1. 选侧缝、肩线等目标边线，用滑块定位切口，或在「叠图」「原样」里点按原边缘。段内位置是曲线参数 t。
2. 输入实际缝止点与胸点之间的距离，在叠图、原样、成样之间切换。墨绿色为成样边缘，淡绿色片段发生刚体旋转，砖红线是新省缝线。胸点保持十字标记，缝止点为空心圆。
3. 「编辑基础净样」能修改胸点和旧省口宽，两个省脚会重新对称。展开坐标区可直接改边线、两省脚和曲线控制点。点应用前会检查新几何。坏工程或非法编辑会保留最后有效稿。
4. 「保存工程」下载 JSON，「打开工程」可继续编辑。同一源、同一浏览器的本地存储可用时会自动恢复。「导出实尺寸 SVG」适合大幅面，「打印 A4 / 存 PDF」使用系统打印或另存 PDF。选实际大小 100%、A4、无页眉页脚，先量 50 mm 标尺，再按行列编号沿虚框平接各页。省口先以直线桥接，裁布前合拢并修顺边缘，再另加缝份。

**示例**　[原始前身工程](examples/front-bodice.dart.json) · [已转肩省的工程](evidence/roundtrip.dart.json) · [肩省成样图](evidence/shoulder.png) · [矢量净样](evidence/shoulder.svg) · [四页 A4](evidence/shoulder-a4.pdf)

## 需求与参照

2026-12-02 查阅原始资料。Seamly 论坛中，Kenny 于 2026-03-31 报告调整后前袖窿多出两英寸，原本需在 Illustrator 建省再转到侧缝，希望在同一参数环境完成。回复讨论旋转点与曲线和通过公式重绘袖窿。由此选择支点、闭旧省、重新开口、重编辑和输出的连续流程。样例采用原创腰省前身，未使用发帖人的尺寸或原图。实测一个浏览器页面可完成改点、转省、保存和重开，未测量真人耗时。[Seamly 用户实例](https://forum.seamly.io/t/how-do-i-create-a-new-dart-and-pivot-it-to-another-location/17069)

| 参照资料 | 追赶的能力和实做 | 当前差距 |
|---|---|---|
| CBSE《Fashion Studies XII》2014 版 §2.7.2，印刷页 96–97，PDF 第 116–117 页 | 教材演示剪新线、合旧省、描新样。系统用真实角度转动一片，能逆转控制点核对 | 教材还涉及多省和公主线，本作限单省一片。[教材](https://www.cbse.gov.in/cbsenew/ebooks/3_XII_Text_Book.pdf#page=116) |
| Eve Tokens，Slash and Spread Method，2020-08-21，2024-08-01 更新 | 原教程从腰省转袖窿，第五步将缝止点退回 2.5 cm。界面单独显示胸点与缝止点，示例默认 25 mm | 教程包含实体纸样闭合和修顺，当前仅做数字验证。[教程](https://www.thecreativecurator.com/slash-and-spread-method-dart-manipulation/) |
| FreeSewing，Printed PDFs are incorrectly sized/scaled? | 其每页标尺和纸张、实际大小指引转化为 A4 页脚 50 mm 刻度，验证时量取 PDF 矢量长度 | 当前仅有 A4 拼页及不限幅面 SVG，纸张实测由使用者完成。[打印校准文档](https://freesewing.eu/docs/about/faq/printing-issues/) |

## 实现与边界

工程版本 `dart-apex/1`。单位 mm，X 向右、Y 向下，`start` 为第一省脚，`seams` 沿未切开的外边界依序走到第二省脚。每段 `points` 为单个终点，或两控制点加终点。旧省围绕 `apex`，以叉积、点积的 atan2 求有向转角。用 de Casteljau 精确拆分目标三次曲线，然后刚体变换移动侧的全部控制点。新省口由切口及其旋转像确定，缝止点沿新省平分线偏离胸点。旧省脚闭合容差 0.001 mm。

原样和变换结果都检查零长边、自交、旧省腿、新缝线及退量，拒绝不明确的多交点切割。相交检查先按 0.08 mm 平面偏差和 0.04 mm 弦长差近似曲线，用在教学尺度；亚毫米内几乎相切的特殊数据仍需人工复核。坐标限 ±2500 mm、3–36 段，仅支持等长旧省腿与小于 90° 的单省，当前不生成缝份、推码或推断穿着合体度。

## 四种界面方向

| 方向 | 组织、材质与操作 | 选择 |
|---|---|---|
| 翻页裁缝教材 | 米纸、大衬线字，一页呈现一步并翻页 | 新旧边线必须往返核对 |
| 天蓝 CAD 黑板 | 深蓝底、细刻度、高密度命令栏，节点直接拖动 | 小屏节点与输入争夺空间 |
| 半透描样纸叠台 | 麻灰方格、墨绿成样、灰虚线原样、砖红省腿，右手设置与读数 | 采用。原样与旋转片同时可辨，小屏把设置排到图下 |
| 双幅工作样本册 | 黑白对页、编号和试样注记，拖动分割线对照 | 两侧点位不易直接比对 |

依据 codex-designer 的 design-methodology、craft-patterns 和纸墨示例收敛。实线、虚线、标记形状与色彩共同区分图层。中文标题使用系统宋体回退，数字为等宽字体。纸样、示意图和示例数据均为本项目原创，引用仅用于方法与需求证据。

## 复现

```sh
node verify/geometry.cjs
node verify/browser.cjs /tmp/dart-atlas-run
python verify/print.py /tmp/dart-atlas-run/shoulder-a4.pdf
```

后两项分别需要 Playwright 和 Chromium、PyMuPDF。可用 `CHROMIUM` 指定浏览器。浏览器验证脚本自建临时回环服务，直接操作公开界面。详见[证据及版本记录](evidence/review.md)。代码和原创素材按 [MIT](LICENSE) 许可，外部参考作品保留原权利。
