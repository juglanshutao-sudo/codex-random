# 定位板纸样 / Switchplate Paper

把 Keyboard Layout Editor 导出的布局换算成毫米，供机械键盘制作者在开料前量轴距、摆放轴体、找出旋转孔的相切与重叠。打开 [数字区 A4 纸样](demo/proof.pdf)，选“实际大小 / 100%”，用直尺检查两端刻线间的 50 mm，再将轴体与十字中心对齐。跨页图按列、行标号排布，沿纸页绘图区角标剪掉一侧页边，重叠 10 mm，对齐两枚十字后固定。

![已渲染的数字区纸样](evidence/numpad.png)

## 生成自己的纸样

需要 Python 3.10+ 和 ReportLab。验证环境 Python 3.12、ReportLab 4.4.9。安装后生成工作流离线可用。

```sh
python3 -m pip install -r requirements.txt
python3 plate.py examples/numpad.json --pitch 19.05 --hole 14 14 --out my-proof
python3 plate.py examples/cluster.json --hole 13.8 14.1 --out rotated-proof
```

输入为标准 JSON 保存的 KLE 整个数组，双引号、带外层方括号。可在 KLE 的 Download 菜单导出 JSON。省略外层数组、未加引号的 JSON5 编辑片段需先导出成 JSON。开孔宽高以轴体供应商图纸为准，默认 14 × 14 mm 仅用于演示。

* [plate.svg](demo/plate.svg) 保留毫米尺寸和孔边中心线，适合直接量尺寸。
* [coordinates.csv](demo/coordinates.csv) 保存轴 ID、KLE 下标、原始键名、轴心和四角。坐标以 KLE 原点为准，右、下为正。四角从未旋转孔的左上开始顺时针排列。PDF 编号可回查此表。
* [report.json](demo/report.json) 列出每一对相切或重叠的孔及源位置。容差 0.0000001 mm。较窄键帽可能确实放不下指定轴体。相交时照常导出纸样，退出码 1；无接触为 0；输入或输出错误为 2。
* [proof.pdf](demo/proof.pdf) 为 A4 全尺寸模板，每页含 50 mm 校准尺。打开数字图像可检查几何，打印缩放仍需实际量尺。本次核验使用数字渲染，无实体打印机。

按 r/rx/ry 旋转组、x/y 增量与 w/h 状态解码。两种原点属性只要出现其一就重置行游标至完整组原点；独立修改角度不重置 y。矩形长键使用主矩形中心。拒绝次矩形、阶梯键、装饰和 ghost 键，包括源数组下标。每份最多 1024 轴、128 页，坐标分量上限 1 km。仅检查矩形轴孔之间的接触，制板还需设计卫星轴、外框、安装孔和工艺公差。

## 需求与三个参照

2026-12-02 实际查阅下列公开资料。需求依据为现成制作者工作流及工具功能，实测改善为从文件一次生成可量的纸样和坐标，未进行用户访谈。

1. SwillKB 的工作流要求整理 KLE Raw data、粘入工具、指定壳板属性后下载 CAD。查阅引导页及尺寸、Pro Tips 指南。本作聚焦拿到纸尺的时刻，保留开孔中心线，未实现其板壳 CAD 功能。[Plate & Case Builder](https://builder-docs.swillkb.com/)
2. 查阅 kle-serial 的 index.ts 反序列化代码，确认行结束、单键宽高和属性语义。再对照 KLE 编辑器 serial.js：两者在显式 rx/ry 对当前游标的重置上不同。此项目以原编辑器为规范，用该实现作独立坐标基准。自写 Python 解码，无源码复制。[kle-serial](https://github.com/ijprest/kle-serial/blob/master/index.ts) · [编辑器固定版本](https://github.com/ijprest/keyboard-layout-editor/blob/580b916084e69e600b2144b0217c8b1d9710daa0/serial.js)
3. 查阅 KeyboardGenerator 的 README 中 Cutout options、Spacing、Preview 和生成流程。FreeCAD 宏支持多种真实轴座、卫星轴及刀缝。此处改用可配置矩形孔，专门回答开料前的几何核对问题。该宏未安装运行。[Axeia/KeyboardGenerator](https://github.com/Axeia/KeyboardGenerator#cutout-options)

## 实验与复现

```sh
python3 v0.py
python3 verify.py
```

* V0 对三对旋转 45° 的 14 mm 方孔施加 +0.001、0、−0.001 mm 间隙。轴对齐包围盒全报相交，分离轴法依次报告分离、相切、重叠。[预设判据](evidence/plan.md) · [原始输出](evidence/v0.txt)
* V1 完成旋转与版面导出。17 键数字区按标准 4 列数字区自绘；独立断言 2u 的 0 键和纵向 + 键轴心、90° 旋转、非方孔边长、分片、输入报错后保留原版、确定性再生成。[实测输出](evidence/v1.txt)
* 公开真实样本为 Alistair Calder 的 Apple Wireless Keyboard KLE 布局。按默认 14 mm 方孔导出 78 键，两张 A4，一对上下方向键 K075/K077 重叠。对照原编辑器全部 78 轴心最大误差 0.000000500 mm，自绘旋转组 6 轴心最大误差 0.000000584 mm（CSV 六位小数）。独立对照旧布局几何，不代表该硬件本身采用示例轴孔。[原始比较](evidence/upstream.txt) · [第二页渲染](evidence/apple-sheet-2.png)
* 实际打开 PDF 和 SVG 的渲染图。确认数字区 17 个孔的位置与方向；首次 SVG 渲染有孔左边未显示，显式重复首顶点后复渲，四边完整。读取 PDF 矢量路径得到 68 条 14 mm 孔边和一条 50 mm 校准线，A4 页面为 595.2756 × 841.8898 pt。

使用 Node.js 对照原编辑器的命令如下。脚本检查两份上游文件的 SHA-256。无需为常规使用或离线测试下载它们。

```sh
base=https://raw.githubusercontent.com/ijprest/keyboard-layout-editor/580b916084e69e600b2144b0217c8b1d9710daa0
curl -fsSL "$base/samples/apple-wireless.json" -o /tmp/p12-apple.json
curl -fsSL "$base/serial.js" -o /tmp/p12-serial.js
python3 check_upstream.py /tmp/p12-apple.json /tmp/p12-serial.js
```

## 来源与许可

本项目的 Python 实现、数字区、旋转组和冲突夹具均为本次编写。ReportLab 按 BSD 许可独立安装。KLE 编辑器的上游实现与 Apple 样本仅在本机作对照，未随仓库分发；截图为本工具生成的尺寸检验输出。参照项目其余内容仅作研究。[KLE 许可及输入输出说明](https://github.com/ijprest/keyboard-layout-editor/blob/580b916084e69e600b2144b0217c8b1d9710daa0/LICENSE.md) · [Apple 样本](https://github.com/ijprest/keyboard-layout-editor/blob/580b916084e69e600b2144b0217c8b1d9710daa0/samples/apple-wireless.json)
