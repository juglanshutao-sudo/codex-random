# 字偶校样 · Typecase Proof

指定本地字体和词单，将每个词按同一字号分别以 `kern=0`、`kern=1` 整形。校样纸先排两行黑字，供设计师判断视觉节奏，再用同一起点叠印实心与轮廓，指出位置变化。查看 [三页 A4 校样](example/plates/proof.pdf)、[完整字形测量](example/plates/metrics.json) 或 [已保存的设置](example/plates/session.json)。

![三页校样，分别展示 AV 和 HH、含有连字的词以及重音字偶和连续调整](evidence/plates.png)

## 运行

在本目录运行。已验证 Python 3.12、系统 HarfBuzz 10.2.0。Debian 可通过 `apt install libharfbuzz0b` 安装运行库。Python 绘图依赖见 [requirements.txt](requirements.txt)。

```bash
python -m pip install -r requirements.txt
python typecase.py render example/session.json --out my-first-proof
```

```text
6 specimens | DejaVu Serif | HarfBuzz 10.2.0
  -102 u  AV
    +0 u  HH
  -251 u  VATER
  -102 u  office AV
  -102 u  ÁV
  -337 u  To Wa
```

生成目录内有 `proof.pdf`、`metrics.json` 和 `session.json`。PDF 可单独寄送；打印时选 A4 与实际大小，核实页脚横尺为 25 毫米。未进行实体打印。重新生成时提供新的输出目录。

要做自己的校样，每行一个 UTF-8 词串，可含单词间空格。以下命令展示如何指定字号与固定的其他 OpenType 特性。两次成形仅切换 kern，保留同一组其他特性。

```bash
python typecase.py init --font assets/DejaVuSerif.ttf --words example/words.txt \
  --size 28 --language en --feature liga=0 --session my-proof.json
python typecase.py render my-proof.json --out my-proof
python typecase.py render my-proof/session.json --out my-proof-reopened
```

设置与导出目录中的设置都以其所在目录为字体相对路径基点。移交可重开的任务时一并提供获准分发的字体；移动后可修改路径，保留 SHA-256。相同文件名但不同内容会在绘图前被拒绝。

## 读数

`metrics.json` 按原词单顺序保存开关两次的所有字形 ID、名字、UTF-8 字节簇索引、笔位置、二维进位和偏移、落墨原点及墨迹外接框。单位是字体设计单位，正 y 朝上。原点为该字形的笔位置加偏移，下一笔位置由当前笔位置加进位得到。墨迹框按实际贝塞尔轮廓求得，空格的墨迹框为 `null`。当两边的字形 ID 和簇序列一致时，`origin_deltas` 列出逐字形的原点差；序列不一致时保留两组原始记录，由读者分别核查。

例字体为 2048 units/em。AV 中 V 的字形 ID 为 57，其 x 原点从 1479 变为 1377，相差 −102 单位，在 40 pt 校样上约为 −1.99 pt。HH 的所有位置均相同。A + 组合锐音符 + V 的第二个字形起于 UTF-8 字节 3。词中连字可能将多个输入字符变成一个字形，查表需以簇定位。

## 范围与复核

支持有单色轮廓的独立静态 TTF 或 CFF OTF、拉丁文字从左到右的单个水平 run、常用标点和组合音标。默认语言 en，可另行指定。支持 1–128 个样本，每个 1–64 个 Unicode 码点，字号 8–60 pt；实际轮廓超出固定纸面时会提示减小字号或缩短词串。字形缺失、彩色字体、变体字体、集合文件和跨脚本排版超出本版范围。工具不修改原字体。

```bash
python -m pip install 'PyMuPDF==1.26.6' 'Pillow==13.0.0'
python evidence/spike.py
python check.py
```

像素检查需要 Pillow 带 RAQM。检查通过公开命令生成新任务、再次打开、对照存档字节，测量三页的 PDF 尺标路径，并将 144 dpi 实际栅格与字形原始墨迹框对齐。更换引擎版本会改变报告的版本字段与 PDF 页脚，因此字节级存档匹配针对上述环境。验证详情见 [V1 实测输出](evidence/v1.txt)，立项依据、参照差距和样张组织见 [设计记录](docs/brief.md)。

## 版本记录与许可

- **V0** 接通系统 HarfBuzz，核对 AV 第二字的位移与 HH 的零差。[可运行验证](evidence/spike.py) · [输出](evidence/v0.txt)
- **V1** 增加自选字体、词列表及特性、摘要校验、可重开设置、墨迹轮廓叠印和可检查的 PDF 布局坐标。已打开生成的三页图像检查叠印、分页与尺标。Pillow/RAQM 与当前程序分别通过独立接口调用 HarfBuzz，记录的测量适用于随附样本；还未测试不同轴位置或垂直文排。
- 原创源码采用 [MIT 许可](LICENSE)。随附未改动的 DejaVu Serif 来自 Debian 的 fonts-dejavu-core 软件包，遵守 Bitstream Vera 的许可条款；DejaVu 修改为公有领域。完整上游版权与发行说明见 [字体许可证](assets/FONT-LICENSE.txt)。引擎与 Python 库为运行依赖。[DejaVu 项目](https://dejavu-fonts.github.io/)

**V2 纸面复核。** 每个 REGISTER 旁都有“ON solid / OFF outline”及实心、空心方块；页眉记录固定 OpenType 特性，超出一行时自动排印完整配置附页。[独立盲审](reviews/visual.md)指出单独传递样张时无法辨认连字开关。新增测试覆盖单特性和 750 个特性的跨页列表。

**V3 定位局部调整。** PDF 叠印下方标明增距和减距字形的数量、横向进位变化绝对值之和与净变化。叠印下方的端点短线分别向上（ON）和向下（OFF）。[逐字形表](example/plates/changes.tsv) 按样本及字形顺序列出源文本覆盖的 UTF-8 字节区间、局部进位差、偏移差及累计原点差；两个轴均采用字体设计单位，数值为 ON 减 OFF。连字可以覆盖多个字母，共簇字形可以共享同一文本区间。两组字形或簇无法对齐时，表格标记原因，JSON 保留两个完整 run。

例如，用示例字体校样 `BC AV`，B 的横向进位增加 38 单位，A 减少 102。五字形的原点差依次为 0、+38、+38、+38、−64。单看净变化 −64 会漏掉方向相反的两处变化；按单个字形归属进位能帮助定位，但不能凭它断定字体采用了哪种查找规则。[V3 验证](evidence/v3.txt)
