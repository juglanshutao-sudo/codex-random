# 乐队变调双谱夹 · Capo Bandbook

从一份 ChordPro 原稿给排练生成两份可编辑和弦谱。键盘手、贝斯手读实音，吉他手读指定变调夹下的按法。打开[示例排练页](demo/rehearsal/rehearsal.html)，可切换声部、直接打印，或分别取用[实音谱](demo/rehearsal/concert.cho)和[吉他谱](demo/rehearsal/guitar.cho)。

## 使用

需要 Python 3.10+，运行工具只使用标准库。在本项目目录执行以下命令，输出目录须为新路径。

```sh
python -B bandbook.py samples/swing-low.cho my-rehearsal --key F --capo 3
```

样例原稿书写 D 调，原夹二品时实际唱 E 调。命令把主唱调设为 F，生成吉他 D 调按法、夹三品。输出目录内的 rehearsal.html 可离线打开。用页首声部选择器决定阅读及打印哪份谱。两份 .cho 独立有效，可发给已有读谱软件的乐手。简配使用传统灵歌的副歌开头及本项目编写的间奏，音乐出处与简配说明在[原谱](samples/swing-low.cho)中。

```sh
# 相对原实音降三个半音，并给吉他夹一品
python -B bandbook.py samples/swing-low.cho lowered --transpose -3 --capo 1
# 以导出的吉他谱重新生成双谱
python -B bandbook.py my-rehearsal/guitar.cho reopened --capo 3
# 读取标准输入，原文件缺少 key 时显式给定其书写调
python -B bandbook.py - handout --source-key D --key F --capo 3 < samples/swing-low.cho
```

--key 指演唱者的实音调；--transpose 是半音偏移量，两者择一，均省略时沿用源实音。--capo 为 0 至 11 品，0 表示空弦。大小调在转调后保持。UTF-8 文本扩展名不限，例如 .cho、.chopro、.pro。错误会报告原因，具体语法错误附行号；全部解析和制页成功后才公开输出目录。已存在的输出路径会使操作终止，原文件可继续使用。

## 算法和输入范围

每个根音、斜线低音独立计算。按升半音数 n 转调时，实音 = 源书写音 + 源夹位 + n，吉他按法 = 实音 − 新夹位，均以十二音级取模。每份输出重写 key 与 capo，保留歌词、节标、非音符标记和源文件的演奏标记。根据源调和目标调之间的字母级数拼写，支持属七、挂留、增减、小调、扩展、6/9、低音转位及 Unicode 升降号。输出两谱可再导入。

支持 key、capo、title、subtitle、artist、composer、lyricist、arranger、copyright、album、year、time、tempo、duration 及对应 meta 记法；支持 verse、chorus、bridge 的起止及短名，普通、斜体和方框评论，[*注释]、[N.C.]，单行 # 源码注释。HTML 显示基本演奏信息与分节，.cho 保留元数据。输入为一首单一书写调、单一源夹位的和弦歌词谱。遇到自定义指法、嵌入文件、Tab、图谱、行内变调、未知和弦或未知指令时，需将其另存为此子集再导入。

## 复验与出处

```sh
python -B evidence/v0.py
python -B tests/check_cli.py
# 可选的实际排版检查，需要 Playwright 和 PATH 中的 chromium
python -B tests/check_page.py
# 可选的外部样例复验，需要 curl 联网获取公开教程
curl -fsSL https://www.chordpro.org/chordpro/chordpro-introduction/ -o /tmp/chordpro-introduction.html
python -B tests/official_import.py /tmp/chordpro-introduction.html
```

[立项与版式取舍](evidence/brief.md) · [需求证据和三个参照](evidence/references.md) · [阶段记录](evidence/stages.md) · [评审记录](reviews/README.md)。打印模板、移调实现和测试均为本项目编写；无捆绑字体、图标包或第三方库。样例使用历史灵歌的少量公共领域唱词，[美国国会图书馆馆藏](https://www.loc.gov/item/2009536941/)保存了 1919 年出版谱。项目未打包该馆藏的图像或录音。
