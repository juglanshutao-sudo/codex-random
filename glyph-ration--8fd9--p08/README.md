# 字模点验

固件作者把屏幕上的文案存成 UTF-8 文本，每行代表同一屏上的一行。本工具将实际 BDF 字形放到指定基线上，指出缺字的行列、伸出屏外的像素，以及移动光标所需的距离。可把校样随翻译审查交付，脱离原始字体重新导出。

![修订后 64×32 屏幕像素的 5 倍放大预览](evidence/fixed-preview.png)

## 试跑一块 64×32 的单色屏

需要 Python 3.9 或更高版本。以下命令在本项目目录运行，无需安装包或联网。首条命令在发现问题时仍会保存报告，严格模式返回 3。

```sh
python glyph_ration.py check examples/5x7.bdf examples/panel.txt --size 64x32 --out out/panel.json --strict
python glyph_ration.py show out/panel.json --pbm out/panel.pbm
python glyph_ration.py check examples/5x7.bdf examples/panel-fixed.txt --size 64x32 --out out/fixed.json --strict
python glyph_ration.py show out/fixed.json --pbm out/fixed.pbm
```

示例首行取自 U8g2 的 HelloWorld 教程，其余三行是本项目编写的温度、状态与电量读数。默认每行基线分别为 6、13、20、27。原稿第三行的“状”“态”在 X.Org 5×7 中没有编码；第四行行进 115 px，有 82 个墨迹像素被裁。改用字库已有的 “Status OK” 并缩写电量文案后，39 次用字全部命中，四行均完整可见。这是缩小英文界面的一种处理，保留中文的产品应选含目标汉字的 BDF 并重跑。真实字库与上游教学例程见[来源记录](docs/research.md)。

## 读校样

- `--x` 指定行起点，`--baseline` 指定首行基线的屏幕 y 坐标，`--step` 指定基线间距。默认行距取字体 ascent 加 descent，屏幕原点为左上角。
- 每个码点保留原字符、从 1 开始的列号和绘制前的光标。命中条目另有字形名、原 BDF 起始行、DWIDTH、点亮像素包围盒和裁掉的像素数。空格可以命中字形并移动光标，墨迹为空。
- 行进是各命中字形 DWIDTH 的和。墨迹为屏幕坐标中的半开矩形；每行裁切统计取像素并集，重叠点只算一次。缺字按跳过且零行进处理，适用于固件采用同一策略的情况。
- 存档含原文件名、输入 SHA-256、逐行逐字诊断及打包的 MSB 优先位图。PBM 为 P4 二值图，黑色代表亮点。退出码 0 表示命令成功，2 表示输入或输出错误，3 表示严格检查检测到缺字或裁切。
- 接受 2.1/2.2 BDF 的水平单色字形，字符集为 ISO10646-1 或 ISO8859-1。未编码字形 ENCODING -1 跳过。按源码点从左向右排字，适用于直接逐字绘图的固件。复杂文字整形、设备字体转换器重新裁剪字模、驱动器写屏方向等须在固件端验证。

## 验收与复验

```sh
python -B -m unittest discover -s tests -v
python -B tools/probe.py
python -B tools/oracle.py
```

首条使用标准库。后两条为独立复验，需要 FreeType 及其 Python 绑定 freetype-py（Debian 可安装 python3-freetype 并使用 /usr/bin/python3）。[校样](evidence/panel.json)、[独立像素核对](evidence/oracle.txt)、[阶段记录](docs/stages.md)及[测试结果](evidence/tests.txt)已随项目保存。

目录 `glyph-ration--8fd9--p08`。项目负责人为本批 P08。应用与自编材料采用 MIT 许可，原字库随附上游[公有领域声明](examples/COPYING)。
