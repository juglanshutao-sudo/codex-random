# Fold Alley · 折城街

用一张 A4 卡纸做一排可以合起的街景。编辑每幢楼的横向位置、宽、高、进深与建筑立面，改变书页开角看纸片如何反折，再输出 1:1 制版图。预置的 Mercer Lane 包含拱廊、钟表工坊、温室、仓库和住宅。

![Mercer Lane 的可折叠纸建筑编辑台](evidence/desktop.png)

## 使用

使用现代浏览器打开 `index.html`，也可在本目录运行 `python -m http.server 8015` 后打开 `http://localhost:8015`。工具运行时无联网、构建或第三方脚本依赖。

1. 点击模型中的立面或右侧建筑清单。修改 **Left edge / Width / Height / Depth**，点 **Apply changes**。坐标从纸张左边缘起算，均为整数毫米。**Add** 会从最大的可用纸面空隙中选位。用 **Remove** 删除选中的楼。
2. 拖动 **Page opening**，或选中滑块后按方向键。0° 是闭合，90° 适合陈列，180° 是平摊。**Flat sheet** 显示实际印样。
3. 点击街名更名。**Save project** 下载可编辑的 JSON。**Open** 重开文件。已应用修改会保存在本浏览器当前来源的本地草稿中。
4. **Export sheet** 输出单页矢量 PDF 或毫米 SVG。推荐打印 PDF，A4 横向、实际大小、100%，关闭适合页面。先测量 50 mm 校准线。红色实线裁开，蓝虚线压谷折，蓝点划线压山折，灰褐线保留作建筑纹样。保持印刷面朝内，合拢两半时将切出的条带推入卡片内侧，然后打开到约 90°。

直接体验的文件：[工程](examples/mercer-lane.fold.json) · [可打印 PDF](examples/mercer-lane.pdf) · [毫米 SVG](examples/mercer-lane.svg)。

## 同一份设计的两种几何

设书脊为原点，固定地面单位向量为 F，活动背页单位向量为 U；两者夹角是 θ。对于同一个横向截面，高 h、深 d 定义了背铰 B=hU、脚铰 A=dF 和反折棱 C=hU+dF。顶片 BC 的长度恒为 d，立面 CA 的长度恒为 h。两端沿纸宽复制为平行铰链。在 90° 时，立面高 h、距背页 d。闭合时各片共面并允许层叠。

把背页平摊到 180° 后，三条原纸压痕相对中央脊依次位于 −h、d−h、d 毫米。左右各一条贯通侧切口，中央脊只在建筑区间之外压谷折。稿件中建筑墨线与顶片纹样随每个纸面投影。预览的填色和选中标记属于界面。

左右页边保留 8 mm，楼与楼间保留 3 mm 纸桥。最小宽、高、深分别为 14、12、6 mm。h+d≤97 mm，在纸张闭合时为层叠纸条保留 8 mm 边缘余量。参数族按 x 区间分离，无法设计跨楼嵌套或任意形状的切口。模型假设纸张零厚度、铰链自由转动，未做实体纸样试折；纸纹、厚度、实际打印缩放与耐久度需实物实测。

## 在侧剖面量测开合

选中一栋楼，切换 **Side section**，拖动同一根开角滑块。橙线表示真实顶片与立面，绿线表示切口之外的完整背页、地页。圆弧是棱点绕脚铰的轨迹。在投影位置为负时，棱点已越到书脊后侧。**Strip range** 给出两个纸片合计的最小和最大水平坐标。折角以平纸为零，谷折记正，山折记负。

例如，钟表工坊的立面长 68 mm、顶片长 19 mm。开到 125° 时，棱点实际高度 55.70 mm，在脊后 20.00 mm；纸条范围为 −39.00 至 +19.00 mm。背铰和脚铰均折 +55°，棱部反折 −55°。**Section SVG** 下载当前姿态的 1:1 侧剖面报告。**Sweep CSV** 下载 0 至 180° 每一度的三个铰点坐标、真实尺寸、折角和投影范围。该报告与用来裁纸的 A4 印样各有单独的导出按钮。

[125° 剖面报告](examples/atelier-section.svg) · [181 个角度的测量表](examples/atelier-sweep.csv) · [独立的测量表复验](evidence/section-check.txt) · [移动端剖面实拍](evidence/section-mobile.png)

## 需求观察和参照

| 已查材料和观察 | 采用的能力 | 本工具的适用界限 |
| --- | --- | --- |
| [National Museum of Women in the Arts，Paper Folding Techniques: Pop-ups，页 2–4](https://nmwa.org/wp-content/uploads/2020/03/Paper-Folding-Techniques_Pop-ups.pdf) 演示切、压、内推的 box fold | 图纸分裁线和两种折线，附校准线和制作顺序 | 不涵盖其它附加式 V 形构件 |
| [Demaine 等，Computational Geometry of Origami Pop-up Cards](https://people.csail.mit.edu/edemaine/papers/Popups_STACS2013/paper.pdf) 将平行脊线与闭合可行性作为几何问题 | 明示闭合层叠、逐角度检验刚体边长 | 采用可解析的一族独立矩形反折，不实现通用可折叠性算法 |
| [Li 等，纸建筑计算设计项目页](https://cg.cs.tsinghua.edu.cn/people/~xianying/Papers/Popup/index.html) 展示从平面片构成的可折纸建筑 | 同一组参数驱动平展图和立体姿态 | 手动编辑单层平行折，未从任意三维网格自动生成 |

**需求推断**：准备课堂或个人卡纸作品时，用户可能想先验证尺寸、楼间纸桥和开合，再花时间裁纸。以上来源展示制作步骤与几何问题；本项目未做访谈或用量调查。五种装饰立面、界面图形与代码均为本项目生成，未嵌入来源图片、字体或外部素材。

## 可复验的证据

从本目录执行以下命令。前三个验证只需 Node / Python 标准库。印样独立解析另需 PyMuPDF，浏览器验证另需 Playwright 和 Chromium。

```sh
python tests/v0.py
node tests/core.test.js
node examples/build.js
python tests/sheet_check.py
python tests/section_check.py
python tests/browser_check.py
```

使用 Node 24.22.3、Python 3.12.14、PyMuPDF 1.26.6、Playwright 1.62.0、Chromium 156。桌面和小屏实拍见 [桌面](evidence/desktop.png)、[390 px](evidence/mobile.png)、[改动后的印样](evidence/edited-sheet.png)。印张实图见 [从 PDF 栅格化的输出](evidence/print.png)。

[潮读巷双楼制版复验](evidence/fdeep-r1/README.md)保存了独立新建的两栋楼、从空白会话重开的工程和 A4 印样。直接打印独立 SVG 时，使用 A4 横向、100% 比例，预览确认单页，落纸后量取 50 mm 标尺。

[V0 预设判据](evidence/V0.md) · [V0 原始运行](evidence/V0-run.txt) · [四个界面方向](evidence/design.md) · [阶段和限制](evidence/versions.md) · [刚体与拒绝用例](evidence/core.tap) · [独立纸张检验](evidence/sheet-check.txt) · [浏览器运行](evidence/browser-check.txt)
