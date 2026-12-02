# 斜裁包边制图台 · Bias Tube Studio

输入方布边长、裁条宽度、单边缝份和错位行数，在剪布前看清每个针位和每条包边的走向。界面支持英寸和厘米。适用于从正方形拼接、压平后两条长边平行的梭织布。两道接缝使用同一缝份。

在本目录运行 `python -m http.server 8000`，在浏览器打开 `http://localhost:8000`。也可用普通浏览器打开 `index.html`。全部资源随项目提供。使用「追踪下一行」沿高亮布行检查去向，用「打印裁图」打印或保存当前计划。「配对针位」的距离是沿缝线从它与长斜边的交点起量。裁图随纸张缩放，布上请用尺转印实际数值。

**示例**　18 in 方布、2.25 in 裁条、0.25 in 缝份，错一行。得到 5 行，余宽 1.301 in，缝线间的总长度预算 121.976 in。编号 R0 对 L1，直到 R4 对 L5。改成 2 行错位，分别得到 1→3→5、2→4。改成 0 则得到 5 个环。[打开 A4 工位单](demo/satomi-18in.pdf)

## 几何与适用范围

设方边 S、裁宽 w、缝份 a。沿对角线剪开，两片的直纹边缝线在斜边交点对齐，熨开并修去突角。缝合后两端毛边之间的直纹投影 H = S − a，长斜边的法向间距 H/√2。整行数为 ⌊H/(√2 w)⌋，余布单列。布面上的宽度沿斜边法向量取。相邻交点沿斜向管口缝线相距 √2 w。两管口缝线之间每行的长度为 √2(H − 2a)。

偏移 k 时，右端边界 i 对左端 i+k，仅接受布面内的相遇点。每一行由相邻两条边界围成；两端都能接上才有布面连接。零错位闭合成环，错过所有布行则提示没有可缝重叠。预算仅计完整行在两条缝线之间的距离，未加末端缝份，未估计折包后的成品宽度。针距、扭转、拉伸、熨压和实际缝份会影响结果。支持 1–100 行；多行时图上会稀疏标号，针位表保留所有重叠交点。

## 工作流与来源

- Sew4Home 的连续包边教程，第 14–26 步给出布背记号、缝线上的错位编号及余料标记。此工具将每个针位换算为可量取的距离。文章还给出带照片的缝制手势。[教程](https://sew4home.com/how-to-make-your-own-continuous-bias-binding/)
- Santa Rosa Quilt Guild 的两页手册；实查第 1 页表格的 20 in 方布、2.5 in 裁宽给出 160 in。第 2 页 A–D 解释直纹拼缝、45° 裁向及管口。这里将面积除以裁宽列为总量上限，另列扣除缝份和余布的预算。[公会手册](https://www.santarosaquiltguild.org/weblog/wp-content/uploads/2018/12/TSW-2018-June21-BiasBinding.pdf)
- Satomi Hoar 展示 18 in 方布、¼ in 缝份、2¼ in 裁宽的曲边餐垫包边，报告做出超过 3 码，并补充如何在缝线交点别针。示例的 121.976 in 约 3.39 码，与报道的下限一致。原作者未给精确成品长度，本项目尚未实际裁布复现。[作者实作](https://www.satomiquilts.com/blogs/tutorials/how-to-make-a-continuous-bias-binding)

## 验证

`python evidence/v0/probe.py` 复现 V0 的三角片对位实验。[V0 数据](evidence/v0/observations.json)

`python tests/oracle.py` 需要 Python 3.9+ 和 Node 18+，以原始三角片独立重建几何，比较布边、缝线坐标、余宽、配对与路径。涵盖 244 组尺寸、0、正负和越界错位，检验换算及公会表格上限。

`python tests/browser.py --out /tmp/bias-studio-captures` 需要 Python Playwright 和 Chromium。可通过 `--chromium /path/to/chromium` 指定浏览器。验证键盘、窄屏触控、导出、五个输入错误、错位切换、单位往返与浏览器重新加载。可用 `pdftoppm -scale-to 1100 -singlefile -png /tmp/bias-studio-captures/plate.pdf /tmp/plate` 检查 A4 打印页。

[版本记录与验收](evidence/iterations.md) · [桌面](evidence/v1/desktop.png) · [窄屏](evidence/v1/mobile.png) · [打印预览](evidence/v1/plate.png)

工作台、裁图、示例与测试为本项目原创，按 MIT 许可发布。外部作者的文章、照片和手册归各自权利人所有。参见 [LICENSE](LICENSE)。
