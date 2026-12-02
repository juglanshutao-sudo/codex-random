# 钢网孔尺

打开焊膏层，选择钢网厚度，定位释放面积比、宽厚比或桥宽需要复核的开口。页面随附从 KiCad 9.0.2 实际导出的 57 孔测试板，原始设计在 [coupon.kicad_pcb](examples/coupon.kicad_pcb)。

## 运行

项目根目录执行下列命令，在浏览器打开 http://127.0.0.1:8077 。页面全部计算在浏览器本地运行。允许本地脚本的浏览器也可以直接打开 index.html。

~~~sh
python -m http.server 8077 --bind 127.0.0.1
~~~

初始厚度为 0.10 mm。选择 0.08 mm，再按详情里的箭头查看相邻疑点。图上的白框、详情、明细行共享开口编号。点击表格中的编号或图形也能定位。切换「只看待复核」可查看全层。CSV 导出当前厚度的全部开口，含生产坐标、Gerber 源行、门槛及相邻开口与实测桥宽。参数窗口支持 1–12 个厚度，支持英文或中文逗号。

命令行使用 Node.js 18+，无需安装包。JSON 中的 flashes 与每档 scenarios.rows 通过 n 对应，pairs 的 a、b 同样引用 n。所有尺寸均为毫米。

~~~sh
node check.js examples/coupon-F_Paste.gbr --thickness 0.08,0.10,0.12 --area 0.66 --aspect 1.5 --web 0.12 > report.json
~~~

退出 0 表示所给厚度都符合门槛，1 表示至少一档有待复核项，2 表示参数或图层未能完整检查，错误写入标准错误。自带案例预期退出 1。

## 本例能查出什么

|钢网厚度|待复核 / 全部|定位例|
|---|---|---|
|0.08 mm|8 / 57|J1 的纵向腰圆间隙为 0.10 mm，共 6 对低于 0.12 mm|
|0.10 mm|23 / 57|另有 15 个 U2 圆孔，直径 0.26 mm，面积比 0.65|
|0.12 mm|23 / 57|同一批圆孔面积比约 0.542|

开口 F045 位于 (16.38, −10.55) mm，源文件第 85 行，与 F047 相邻。根据需要在检查参数里替换供应商门槛。厚度改变释放比和宽厚比，Gerber 上的相对位置及桥宽固定。相比对齐钻孔，本项目核算焊膏图形与钢网厚度的组合。

## 几何判据与边界

- 面积比取 A/(P×t)，宽厚比取短边或直径除以 t。圆与腰圆使用圆弧的解析面积和周长。矩形宽高为 w、h，若为圆或腰圆则 r=min(w,h)/2，若为矩形则 r=0；A=wh−(4−π)r²，P=2(w+h)−(8−2π)r。
- 每个轮廓表示成一个轴向矩形核向外扩展半径 r。矩形保留原核，腰圆的核退化为线段，圆的核退化为点。先算两个核之间的欧氏距离，再减去两半径并截到零，得到闭轮廓间距离。因此对角开口即使外包矩形交叠仍可保留正桥宽。沿 X 轴的包围盒只做候选对排除。
- 阈值相等时通过，浮点容差为 1e−10 × max(1, |门槛|)。间隙 ≤1e−10 mm 始终标记接触/重叠，其单孔比值留空，需复核真实合并开口。在报告中原始孔径的几何面积保留。
- 支持单层正极性，绝对 X/Y 坐标，FS 的 L/T 省零，MO 的 MM/IN，ADD 的无内孔 C/R/O，Dnn 孔径切换，D02 移动，D03 闪绘，可省略已有当前轴。只接受明确的操作码。G01、LPD、恒等变换及通用 X2 属性可读。若有 FileFunction，只接受 Paste,Top/Bot。未声明时由操作者选择焊膏层。
- 首个不支持或损坏的指令会终止整层检查，显示原指令及行号。宏、线段和圆弧绘制、区域、清除极性、负片、内孔、多边形、旋转、镜像、重复和缺文件结束符均不进入通过判定。输入上限 4 MiB、3000 次闪绘、10000 个待复核开口对。达到上限应按独立加工区分析并另核分区边界。
- 工具进行二维几何筛查。实际印刷的转移率、三维孔壁、粉末粒径、表面处理、刮刀及焊膏流变性仍须结合钢网厂流程核定。

## 需求依据与本项目假设

观察日期为 2026-12-02。本项目用公开生产流程作为直接需求依据，测试板及阈值比较由作者制作。

|实际参照|观察到的流程或判据|本项目采用处与差距|
|---|---|---|
|[Eurocircuits，Solder Paste Data Preparation](https://www.eurocircuits.com/technical-guidelines/assembly-manufacturing-technology/solder-paste-data-preparation/)|厂家用客户提供的焊膏层核对开口，按每种可用厚度评估印刷体积，给出宽厚比下限 1.5、面积比应大于 0.66。|提供同一图层的多厚度比对。未复核铜焊盘与元件引脚匹配，也未验证体积需求。|
|[Ucamco，Gerber Layer Format Specification 2024.05](https://www.ucamco.com/files/downloads/file_en/456/gerber-layer-format-specification-revision-2024-05_en.pdf)|第 4 章描述坐标、孔径和闪绘，D03 省略某轴时取前一位置；Paste 属性描述焊膏位置。|保留物理坐标、孔径号与源行，仅覆盖明确列举的子集。|
|[Indium，Powder Choice and Stencil Design Guidelines，第 2 页](https://www.indium.com/wp-content/uploads/2025/03/Powder-Choice-and-Stencil-Design-Guidelines-APPNOTE-97742-A4-R4-1.pdf#page=2)|面积比定义为开口面积除以侧壁面积；文件使用 ≥0.66 并将可印刷性与粉末选择相联系。|默认选择含等号的面积比边界，显示数值供严格大于制程自行判别。未模拟颗粒通过。|

原型假设制板人员已选焊膏层，能提供实际钢网厚度，并需要回看出问题的坐标。0.12 mm 桥宽仅为演示门槛，来自该示例薄桥的设计意图。绝对误差、材料和加工参数均未从制造实测反推。

## 复核和素材

~~~sh
python prototype/v0.py
node checks/geometry.test.js
python checks/browser.py
~~~

最后一条需要 Python Playwright 及系统 chromium，会使用临时回环 HTTP 服务。两张操作截图、CLI 原始 JSON 与测试记录均在 [evidence](evidence/) 中。重新从原板生成焊膏层可运行以下命令，时间属性随导出时刻变化。

~~~sh
kicad-cli pcb export gerber -l F.Paste -o /tmp/coupon-F_Paste.gbr examples/coupon.kicad_pcb
~~~

源码、测试板、Gerber 样本与项目内截图由本项目原创，按 [MIT 许可证](LICENSE) 提供。外部资料仅列来源，字体使用系统回退。阶段决策与界面比较见 [阶段日志](STAGES.md)。
