# Taper Atelier · 纸罩放样台

量出每只圆环的半径与距顶端的垂直高度，即可得到一套等比例 A4 裁片。每段可以向外张、向内收或保持直筒。工具自动选择共同的分片数，使上下相邻裁片的接缝和四等分定位记号逐一对齐。

[打开本地工作台](index.html) · [钟形九页打印稿](evidence/bell-lantern.pdf) · [样例装配表](examples/bell-print/assembly.md)

![工作台及实际生成的钟形纸罩](evidence/desktop.png)

## 制作一只钟形罩

1. 在现代浏览器打开 `index.html`。也可在本目录运行 `python -m http.server 8000 --bind 127.0.0.1`，访问 `http://127.0.0.1:8000`。
2. 默认 Bell lantern 的四行分别为 `0 30`、`36 64`、`54 64`、`88 46`。第一列是自顶向下的高度，第二列是半径，单位 mm。高度差决定分段高度。用直径测量时先除以二。
3. 点击 **Develop pattern**。**Silhouette** 显示罩体，**Inspect band** 选择待查的那一段，**Cutting sheet** 显示该段的展开图。按 **Save profile** 下载 JSON，日后用 **Open profile** 继续。应用还会在当前浏览器允许时记住上次成功生成的参数。
4. **Print set** 已包含全部份数，钟形罩共九页；选择 A4 纵向、实际大小或 100%，关闭页眉页脚。也可打开已生成的[钟形整套印稿](examples/bell-print/print.html)。若单独导出 **Export sheet SVG**，每个不同的 band 按装配表所示份数重印。
5. 在每张纸上量横向 50 mm、纵向 10 mm 的校尺；标出朝向页眉的上口，沿实线剪，定位短线保留。将画线面朝里滚弯，邻片的直边搭到虚线，接舌藏在内部，保持接缝圆滑。每层先合围，再从顶到底逐层对齐面板接缝和三个短记号；环口对接，在内侧用短纸胶带桥接。先用废纸试围实物。

Studio drum 演示等半径直筒：半径 80 mm、高 118 mm、搭接 8 mm，三张裁片。每片净宽约 167.552 mm，绕合后净周长约 502.655 mm。[直筒打印包](examples/drum-print/print.html)

## 批量输出与验证

浏览器应用仅使用本地 HTML、CSS 和 JavaScript，无需安装。命令行使用 Node.js 18 或更新版本，仅依赖标准库。输出目录须为新目录。

```bash
node cli.js examples/lantern.json /tmp/taper-lantern-new
node cli.js examples/drum.json /tmp/taper-drum-new
node tests/pattern.test.js
```

输出的 `profile.json` 可重新导入；每段有一个 SVG，`print.html` 已按数量排页，`assembly.md` 列出每片两端净弧长、斜长和装配顺序。同名输出目录受保护。JSON 的 `version` 固定为 1，`stations` 是两到十二组数字对，第一行高度为零，高度递增至少 1 mm，半径范围 2–1000 mm，搭接 2–20 mm。

可选浏览器回归使用 Python、Playwright、PyMuPDF 和 Chromium。脚本在本机回环地址临时启动 HTTP 服务，编辑失败样例、加载预设、下载及重新导入 JSON、重新打开 SVG、测量原生弧线，并从 PDF 矢量坐标复核每页校尺及纸幅。

```bash
python -m pip install playwright pymupdf
python -m playwright install chromium
python tests/browser.py
```

保存实测截图与九页 PDF 可加 `--evidence evidence`。[桌面](evidence/desktop.png) · [窄屏](evidence/mobile.png) · [真实裁片](evidence/cutting-sheet.png) · [设计与验收目标](evidence/design.md)

## 放样原理与适用范围

设单段半径之差的绝对值为 d，垂直高度为 h，斜长 s = hypot(d,h)。相同半径时，每片为净宽 2πr/N、高 h 的矩形。两端不等时，N 等分后的圆心角 θ = 2πd/(sN)，每端的展开半径为 rs/d，其弧长恰为 2πr/N。斜边外另加直向搭接，整圈净周长独立于搭接宽度。极小曲率用稳定的半角公式定位，当弓高小于 0.001 mm 时用弦线绘制，避免超大圆半径的渲染误差。

从一份开始尝试共同的等分数，直至每段连同接舌都可放进 184 × 210 mm 的作图区，且每片圆心角不超过 180°。这保留上下相同的分片相位。过高的轮廓可以插入一个共线的中间环。范围限于共轴圆环和分段直母线；纸厚、材料回弹、包边余量与灯具结构需单独处理。输出用于纸外壳试样。验证涵盖数字导出与测量，实纸手工装配尚未实测。

## 工艺依据

- 3Chooks 的制作者教程区分直筒用矩形、上小下大型用弧形，并示范根据圆环周长另加搭接。这里采用同一轮廓中的两种放样方式，接舌宽度在净周长外计算。教程处理单个包布灯罩，本项目把多层纸罩拆成可逐层核对的环带。[3Chooks Lampshades 制作步骤](https://3chooks.com.au/blogs/news/instructions-for-making-lampshades)
- 密歇根农业推广公报第 6–8 页要求绕标记好的肋条滚动框架，标出上下缘、接缝、内面，再把纸样扣回框架校正。这里用角向四分记号和逐层清单来保留装配基准，省去逐层滚画。由该工艺推断分层对准值得支持；没有用户访谈或采用率数据。[Michigan Extension Bulletin 298](https://archive.lib.msu.edu/DMC/Ag.%20Ext.%202007-Chelsie/PDF/e298.pdf#page=6)
- Templatemaker 的单个截锥提供独立的顶部、底部、垂直高度及接舌尺寸，并建议保持弧面接舌平滑。这里把接舌的虚线定义为搭接到位线，按整个多层轮廓统一分片，每页可直接从同一种 A4 纸剪出。[Templatemaker 截锥生成器](https://www.templatemaker.nl/en/cone/)
- Blocklayer 的整尺展开工具区分屏幕标尺与打印比例，并提供大纸输出与分页提示。本工具使用两个方向的印刷校尺和固定 A4 幅面，以多个等角实物裁片替代拼贴大幅纸样。[Blocklayer 公制圆锥放样](https://www.blocklayer.com/cone-patterns)

实现、示例、矢量图和截图均为本项目原创。代码与示例按 [MIT 许可证](LICENSE) 发布；外部资料只作工艺参考。

## 裁前套环试样

在工作台点击 **Print fit gauges**，会单独打印一组窄纸条。每行对应一个高度的圆环。沿长方形外框裁下，下一条的平端搭到前一条的虚线，胶带固定，直到合围。把量环套在实物框架外侧，用铅笔标记松紧并修改对应站点的半径，再生成整套罩体。如实际周长与设定相差 ΔC，相应半径修正量为 ΔC/(2π)。

钟形示例的量规三页，各含四种半径站点的纸条；只剪需要测的行即可。命令行输出另附 `fit-gauges.svg` 单页母版，按其上标出的每环份数打印。量规的分条数为裁片分片数的整数倍，条形接舌另计。下列 PDF 是实际从工作台导出的印稿。[三页套环量规](evidence/bell-fit-gauges.pdf) · [量规预览](evidence/fit-gauges.png) · [裁前问题修复记录](evidence/V2.md) · [实尺度量记录](evidence/V3.md)

输入接舌宽度必须小于每一段上下两端中较窄端的单片净长。遇到颈部过窄，程序会给出所在带号、分片份数和可用净长。接近直筒的小圆心角使用局部三次曲线，以保持有限精度软件中两端点与切向的精确程度。

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P11-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
