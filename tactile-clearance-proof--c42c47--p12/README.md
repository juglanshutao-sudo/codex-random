# 凸线图净距尺

教师制作一张加州震中教学触图时，哪条经线需要在圆点旁断开？打开 [原图校样](examples/before/index.html) 并选择清单第一个元素对，可以看到北部震中与西经 123° 经线的重叠位置。对照 [修改校样](examples/after/index.html)，四个震中的坐标均保留，经线靠近点符号的部分已截短。校样中 4 对间距不足降至 0 对，另有 4 对同线分段需要人工确认。

## 对自己的图测量

在本目录运行，Python 3.9+ 标准库，无需安装依赖。输出目录必须是新路径。双击结果目录的 index.html，Tab 选中元素对后按 Enter 定位。独立的 proof.svg 保留可重开的矢量见证，measurements.json 包含两端的毫米坐标及未测清单。普通浏览器可直接打开；本机受管 Chromium 使用临时回环 HTTP 端口。

```sh
python proof.py examples/before.svg new-proof --medium 微胶囊纸
python check_geometry.py
python verify.py
```

页根提供 width、height（mm）及等比 viewBox。支持直属实心 circle（data-role="point"）以及圆端 line、无填充圆端圆连接 polyline（data-role="grid"），每项必须有唯一 id。请参照 [完整输入](examples/before.svg)。网格用 data-family 标明方向族；可选 data-track 将同一根网线的断开片段归组。所有同族不同网线逐对检查，因而覆盖相邻网线；异族及同线分段交人工确认。点对点、点对网格均计算，不豁免重叠。路径、分组及未支持的呈现属性列入人工复核；全局样式、脚本、非均匀缩放拒绝处理。输入须为此简单子集，剥离编辑器元数据再导出。校样仅重绘已测对象。介质名称随清单保存，实际触高和触读仍需制版人员试印。

## 来源及适用边界

2026-12-03 直接下载两份 PDF，用 pdftotext 阅读指定章节；读取 APH 儿童指南网页的 Simplify 条目。下列是资料直接说明的要求；以本工具实现自动测量是据此作出的工作流程推断，未经教师访谈。

|参照|直接观察|本工具的做法及差距|
|---|---|---|
|[BANA 2022](https://www.brailleauthority.org/sites/default/files/tg/Tactile%20Graphics%20Standards%20and%20Guidelines%202022_a11y.pdf)，3-9 页|§3.4.3.11 点与其他组件间必须至少 3 mm；§3.4.3.9 推荐网格间隔至少 1 cm|分别标“必须”“推荐”。网格采用边缘间隔这一保守解释；本版本只覆盖明列的组件，不检查区别不同形状时的符号直径。|
|[APH 图库说明](https://imagelibrary.aph.org/aphb/TGIL%20read%20this%20first.pdf?v=1)，第一页|模板必须按教学目标及制作介质调整，线宽与间距随方法而变|保留介质和最近点见证；缺少实物测量及输出设备补偿。|
|[APH 儿童触图指南](https://sites.aph.org/files/research/illustrations/)，Simplify|过多的线和元素给逐段触读带来困难；建议删减不必要细节|示例只缩短经线，不移动震中。删减是否保留教学信息由制作者决定。|

样本经纬度来自 [USGS FDSN 查询](https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime=2024-01-01&endtime=2024-01-02&minmagnitude=2&minlatitude=32&maxlatitude=42&minlongitude=-125&maxlongitude=-114&orderby=magnitude&limit=4)，2026-12-03 提取并冻结 4 条事件 ID、经纬度于 examples/events.json。因数据目录会订正，可按 ID 对照。美国政府地震目录事实数据，参见 [USGS 使用说明](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)。原创教学图为线性经纬网示意，每度 12 mm，非等距地图。make_examples.py 依据冻结数据构图并仅补建缺失样例，原创代码与示例图以 MIT 许可发布。参考指南只链接原文。

## 验证记录

**V0** 假设：中心距会漏报含描边的拥挤处。以手算轮廓净距为基线，改变线宽、折角、接触关系与圆半径；大于 10⁻⁹ mm 的误差或见证长度错误即失败。实现线段投影、交点、圆盘半径与圆端线宽扣除。六个基准原始结果见 [v0.txt](evidence/v0.txt)。平行例中心距 12 mm、边缘 10 mm。

**V1** 将核心接入严格 SVG 读取、角色规则、清单、图上定位、导出与地震图改版。对相同物理图的 viewBox 及全部几何量放大十倍，45 项结果复测；另插入路径检查人工列表。原图两处重叠，另两处分别为 1.926、2.144 mm。改版 87 对量测，0 对低于阈值；见 [v1.txt](evidence/v1.txt)。图面设计比较了总表、前后并排、局部放大卡、左图右表四种方向。选用左图右表，使一张完整图和任一行共享位置；窄屏改为上图下表。已实际在 Chromium 的 1200×820 和 390×844 视口用 Enter 选中见证，复开 SVG 并检查无横向溢出。截图：[桌面](evidence/desktop.png)、[窄屏](evidence/mobile.png)。可选复验需 Playwright、/usr/bin/chromium，在项目根目录执行 python evidence/browser_check.py（刷新截图）。

当前主要差距是现实编辑器的分组、路径及非圆线端需要制作者先做转换；尚未在实际压印介质或盲人读者处实测。
