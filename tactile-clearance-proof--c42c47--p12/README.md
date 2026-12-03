# 凸线图净距尺

[打开 V3 改版净距对照](examples/comparison/index.html)，查看每个震中在修改前后的净距和对应见证。

教师制作一张加州震中教学触图时，哪条经线需要在圆点旁断开？打开 [原图校样](examples/comparison/before/index.html) 并选择清单第一个元素对，可以看到北部震中与西经 123° 经线的重叠位置。对照 [修改校样](examples/comparison/after/index.html)，四个震中的坐标均保留，经线靠近点符号的部分已截短。校样中 4 对间距不足降至 0 对，另有 4 对同线分段需要人工确认。

## 对自己的图测量

在本目录运行，Python 3.9+ 标准库，无需安装依赖。输出目录必须是新路径。双击结果目录的 index.html，Tab 选中元素对后按 Enter 定位。独立的 proof.svg 保留可重开的矢量见证，measurements.json 包含两端的毫米坐标及未测清单。普通浏览器可直接打开；本机受管 Chromium 使用临时回环 HTTP 端口。

```sh
python proof.py examples/before.svg new-proof --medium 微胶囊纸
python check_geometry.py
python verify.py
```

页根提供 width、height（mm）及等比 viewBox。支持实心 circle（data-role="point"）以及圆端 line、无填充圆端圆连接 polyline（data-role="grid"），每项必须有唯一 id。请参照 [完整输入](examples/before.svg)。网格用 data-family 标明方向族；可选 data-track 将同一根网线的断开片段归组。所有同族不同网线逐对检查，因而覆盖相邻网线；异族及同线分段交人工确认。点对点、点对网格均计算，不豁免重叠。额外支持普通 g 分组及其继承的五种绘制属性（fill、stroke、stroke-width、stroke-linecap、stroke-linejoin），以及 translate、rotate、等比 scale 和无镜像的相似 matrix。单子路径、开放、圆端圆连接的无填充 M/L/H/V（绝对或相对）按折线精确测量。曲线、闭合、多子路径、非均匀或镜像变换、未支持的呈现属性列入人工复核；全局样式、脚本、非均匀缩放拒绝处理。输入须为此简单子集，剥离编辑器元数据再导出。校样仅重绘已测对象。介质名称随清单保存，实际触高和触读仍需制版人员试印。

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

V1 冻结证据保存在 examples/before、examples/after 及 evidence/v1.txt，历史校样用于重现评审反例。

## 冻结修订及复验

**V2**　在 375 px 视口复现初审反例：V1 原图选第三项后进入独立 SVG，从 1 个定位变为 4 个。修正后页面同步保留所选元素对、实测、阈值和列表高亮；打开矢量校样带入同一片段。桌面及窄屏分别用鼠标选原图第三对、用键盘选改图第一对，打开独立 SVG、重新载入相同地址都只显示目标。无片段原图仍呈现 4 处。受管 Chromium 实测直接访问本地 HTML、SVG 均报 ERR_BLOCKED_BY_ADMINISTRATOR；相同静态文件通过临时回环 HTTP 地址完成操作验证。可在项目目录运行 `python -m http.server 8000 --bind 127.0.0.1`，访问 /examples/comparison/。

**V3**　以稳定 point ID 及网线 family + track 配对，对每组取最小净距，前后各自链接该次最近见证。缺失及新出现的标识列入其他关系供人工匹配。四个原有不足修订后分别为 4.100、3.842、5.039、5.167 mm；另有四项新增分段需制作人确认。加入嵌套分组、旋转、平移、等比缩放及线性路径测试，手算 4 mm 与输出一致；曲线与非均匀缩放均进入人工复核。实物触高、纸张变形、触读效果仍待实际试印。矢量导出为几何校样，实际压印请使用制作者原图。

```sh
python compare.py examples/before.svg examples/after.svg new-comparison
python check_geometry.py
python verify.py
PYTHONPATH=. python evidence/revision_check.py
```

最后一项需要 Playwright 和本机 Chromium，重新生成 V3 截图。见[实测结果](evidence/v3.txt)、[桌面](evidence/v3-desktop.png)、[窄屏](evidence/v3-mobile.png)。几何核心与生成交付件只需 Python 标准库。

[V3 独立复验 · 初审与终验](reviews/acceptance.md) · [本批作品目录](../_lab/batches/20261202-c42c47b00d5e/report.md)
