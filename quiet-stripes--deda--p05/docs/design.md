# 立项与方法（2026-12-01）

P05 负责人负责本目录。面向从排版软件导出 PNG 的标签制作者，他们希望知道“哪个位置该留出几像素，哪个条纹有问题”。GS1 UK 的放置工作指引要求将条码和静区避开裁切、折缝等。其设计指引列出 EAN-13 左 11X、右 7X。Inkscape 的 Render → Barcode → Classic 允许输入号码和条高生成矢量图；这一工作流可以产出排版稿，但导出后，近邻图案和裁边仍可能改变空白。能否减少打样返工是项目推断，未作用户访谈或速度测量。

|查阅对象与范围|采用与差距|
|---|---|
|[GS1 UK 设计准则](https://www.gs1uk.org/standards-services/get-market-ready/qr-codes-powered-by-gs1/design-guidelines)、[GS1 规范 5.2.3.4 表](https://www.gs1uk.org/sites/default/files/inline-files/GS1_General_Specifications.pdf#page=252)、[放置工作指引](https://www.gs1uk.org/knowledge-hub/barcodes/where-should-a-barcode-be-placed)，查阅 EAN-13 两侧净空与放置条件|按扫描行给出像素、X 及距阈值的差；数字预检未测反射率、印刷质量等级或包装表面的形变。|
|[Inkscape extensions](https://gitlab.com/inkscape/extensions/-/blob/master/barcode/Ean13.py)，读本机 Inkscape 1.4-6 的 render_barcode.inx 与 barcode/Ean13.py|参照真实的数字→排版工作流，本工具反向读取输出像素。范围限主符号，未解附加码。|
|[ReportLab EAN widget](https://hg.reportlab.com/hg-public/reportlab/file/tip/src/reportlab/graphics/barcode/eanbc.py)，读并运行 4.4.9 的 Ean13BarcodeWidget|它可独立绘制 95X 码身，且默认静区每侧 9X；本项目用完整排版输出作外部编码基线，显式设置非对称静区。|
|[ZBar](https://github.com/mchehab/zbar)，通过系统 0.23.93 的公开 C API 实际解码 fixtures|核对能否读及实际数字。解码器接受号码不意味着栅格样稿满足留白要求。|

承诺给出可用 CLI、数据值、每个被选行的 95 模组实测、护栏与数字/奇偶/校验账目、左右连续静区、分歧坐标、退出码、可重开的 JSON。重点是容纳印前栅格化造成的非整数模组宽度并拒绝无效码。斜视拍照和热敏打印增益是现实限制。所需资源为 Python、Pillow、公有领域样图和可选系统 ZBar，独立生成样稿还需 ReportLab。

V0 最大不确定性是仅看“能否解出”能否发现实质问题。用与程序无关的 128 阈值统计外部图中心的各游程。实测首末墨迹 x=20、209，码身共 190 px，X=2；左侧 20 px 距 11X 差 2 px，右侧 20 px 足够。原始记录见 evidence/v0.json。验收要求 V1 同时给出数字与左侧差额，且错误校验码、单行伤损、整张空白、冲突号码都不得给出整体通过。高目标为在同一解码策略下支持更多真实读向或复杂成像。
