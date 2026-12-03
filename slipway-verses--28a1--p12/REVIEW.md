# 阶段记录

|阶段|目标和实改|实际验证、结论及边界|
|---|---|---|
|V0|先写 24 行，以四组六行共享同位叙事角色，在建界面之前试验数字寻址和等宽纸带。|[试验](evidence/v0/README.md)与[原始输出](evidence/v0/probe.txt)。正文 4096 个，检查六个交错选本。只验证名义几何。|
|V1|新增双栏诗册、单行前后翻、整张母诗、按码复读、编选对读、PDF 四张纸叶与单页藏书票。|[网页](evidence/v1/browser.txt)、[纸面文字提取](evidence/v1/paper.txt)、[49152 次翻条](evidence/v1/exhaustive.json)。独立盲看发现 PDF 字形渲染失败。V1 的藏书票虽单页，纸张实际为 Letter；当时测试只数页数，输出中对 A6 的描述有误。两份旧文件保留在 evidence/v1。|
|V2|根据独立盲评修正纸叶嵌入字体，将 CID 键控 CFF 的子集转换为有连续字形索引的 TrueType 并保留 Unicode 映射。藏书票在 CSS 中指定毫米尺寸。|[四叶全部字形](evidence/v2/raster.txt)、[字体类型与映射](evidence/v2/embedded.txt)、[校尺与裁线](evidence/v2/paper.txt)、[A6 券](evidence/v2/bookplate.png)。Poppler 和 MuPDF 实际绘制 24 句，共 48 次；作者逐张看图。相同测试对原故障 PDF 报错。|
|V3|从知道六位数深化为可以交给另一位读者的选本。新增复制页码、剪贴板不可用时选中数字、纸票重读提示；四张纸各自载有叠放顺序和装订说明。加宽手机箭头。完成三篇固定前五行的编选对照和 12 份交错、随机细读。|实际浏览器复制，再从实际输出的一页票取出 `122213`，由独立浏览器会话输入并核对六句。[端到端](evidence/v3/browser.txt)、[四叶重绘](evidence/v3/raster.txt)、[全部组合](evidence/v3/exhaustive.json)、[读诗笔记](READINGS.md)。无实体打印机或剪装的实测。|

## 独立审查

初版冻结 `5dc1ba4e`。评审者 /root 在读取设计理由之前打开桌面、触屏、纸页和藏书票四张输出图，发现裁线与散字可见、中文正文缺失。[独立初审](reviews/practical-v1.md)

V2、V3 的修复及上表是实现者实测；独立终审由项目目录内冻结版本对应的评审记录给出。

## 故障重放

```sh
python tests/raster.py evidence/v1/cut-leaves-v1.pdf /tmp/slipway-old-render
python tests/raster.py samples/cut-leaves.pdf /tmp/slipway-new-render
pdffonts samples/cut-leaves.pdf
```

首条命令应返回 1。两套渲染器都从真实 PDF 绘制像素，另用 Pillow 直接读取原始 Noto 字体画出每句参照字形，在 144 dpi、2 像素边缘容差下核对正文的查准率和召回率均达 0.94。它可检出正文缺失与字形大面积错误。源文核对、纸上可见性与诗意通顺分开验证。

## 冻结版本终审回执

已在声明范围内通过。经验证的代码提交为 b9c1778014099cbd2e3b2497c390b6ecd6e5e6bf。

- [/root 的复验记录](reviews/practical-final.md)
