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

## 比较翻译修订

```sh
python glyph_ration.py diff out/panel.json out/fixed.json --strict --pbm out/change.pbm
```

保留屏幕尺寸相同的前后两份校样即可离线比较。示例改动 178 个可见像素，其中 102 个点亮、76 个熄灭；变化范围为 [0, 14, 64, 28)。差异 PBM 中的黑点代表状态发生改变。输出逐码点的缺字次数变化及逐行的屏外像素变化。反向比较会以退出码 3 标出两个重新出现的缺字和第 4 行新增的 82 个屏外像素。仅发生正常像素变化时严格模式成功。[正向比较](evidence/v3-diff.txt) · [反向比较](evidence/v3-regression.txt) · [差异位图](evidence/change.pbm)

按行号比较裁切，多行重排可能改变行号对应的文案。不同字符总量的修订同时显示各自命中数和总数。变更检测针对新增的缺字次数及任一行的裁切增量。相同计数下更换位置的缺字仍可在逐字明细中定位。比较范围为单色屏幕的最终可见像素。两份存档的字体、文案、基线和起点允许不同。若要单独观察文案修订，应固定字体和排版设置。

## 存档校验

新生成的 `glyph-ration/2` 存档用 SHA-256 覆盖除摘要字段本身以外的整个 JSON 对象。校验采用排序键、紧凑分隔符、UTF-8 的规范序列化。缩进变化和调整字段顺序不会导致误报。读取时复算逐字覆盖、行进、包围盒等明细，同时检查位图行长和末字节补位，再允许输出。损坏的输入返回 2，保留已有输出文件。摘要用于检测意外改动；控制整个文件的写入者也能重新计算摘要。旧版存档保留原有像素和汇总，打开时会提示缺少摘要，其像素内容须与另存的可信校样核对。[旧版原稿](evidence/panel.json) · [新版原稿](evidence/panel-v2.json)

## 验收与复验

```sh
python -B -m unittest discover -s tests -v
python -B tools/probe.py
python -B tools/oracle.py
```

首条使用标准库。后两条为独立复验，需要 FreeType 及其 Python 绑定 freetype-py（Debian 可安装 python3-freetype 并使用 /usr/bin/python3）。[校样](evidence/panel.json)、[独立像素核对](evidence/oracle.txt)、[阶段记录](docs/stages.md)及[11 项测试结果](evidence/v3-tests.txt)已随项目保存。

目录 `glyph-ration--8fd9--p08`。项目负责人为本批 P08。应用与自编材料采用 MIT 许可，原字库随附上游[公有领域声明](examples/COPYING)。

[独立评审、反例与复验记录](../_lab/batches/20261202-8fd9f3ac07/reviews/P08/)
