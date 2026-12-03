# P11 省道搬家 · 独立产品验收

评审者 creative_review，未参与实现。从 bfdc2c2d 的项目子树以 git archive 解包独立运行，盲看记录见 [visual.md](visual.md)。在单片、单省、无缝份的数字教学版范围通过。

## 从纸样到可复用制品

Chromium 156 真实操作初始 36.0 mm 侧缝省，经控件换至肩线、改胸点、退量置 18 mm、保存工程。刷新、交替导入原始前身和刚保存工程后状态正确。坏 JSON 或 9999 mm 退量均保留有效工程。在 390 px 宽度点中袖窿，并用键盘移动滑块。另由浏览器读取导出 SVG，重开的 SVG 与肩省工程分别和冻结版样例逐字节一致。

从实时页面生成四页 A4 PDF，逐页以 PyMuPDF 解析。页码为 1-1、1-2、2-1、2-2，页面为 209.889 × 297.011 mm，每页 50 mm 标尺皆为 49.99916 mm。检查的是浏览器打印及 PDF 矢量长度。实体纸张尺寸、拼接、缝合及穿着效果未测。

## 算法与边界

geometry.js 用有向转角合拢等长旧省腿，分割目标边线并旋转整段，包括三次曲线的控制点。对默认七条边从 t=0.01 到 0.99 各选 99 处，用几何恒等式复算新口宽 2R sin(|角度|/2)，全部 693 个位置求解成功，最大偏差 4.27 × 10⁻¹⁴ mm。独立运行随附的手算与反例，得口宽 960/37 mm，逆转控制点、零长或自交边、内凹多交点和非法退量均按预期。对极近相切曲线，折线近似的误差边界仍适用。

- 教材第 96–97 印刷页的核心是剪新线、合旧省后描新边。核对了纸样、图层和实际导出中的转动几何。[CBSE《Fashion Studies XII》](https://www.cbse.gov.in/cbsenew/ebooks/3_XII_Text_Book.pdf#page=116)
- 默认缝止点退开 25 mm，胸点仍独立标记。现有功能覆盖单省重定位；实体修顺、添缝份仍是后续制版工序。[Eve Tokens 教程](https://www.thecreativecurator.com/slash-and-spread-method-dart-manipulation/)
- 各页有校尺、分块标识与实际大小说明，形成可自行核验的打印输出。[FreeSewing 打印校准](https://freesewing.eu/docs/about/faq/printing-issues/)
- 实际求助者希望从原先没有省的位置建立新省并转走。此工程能重定位已有单省，需求依据有对应的具体场景，覆盖的是后半段。[Seamly 原帖](https://forum.seamly.io/t/how-do-i-create-a-new-dart-and-pivot-it-to-another-location/17069)
