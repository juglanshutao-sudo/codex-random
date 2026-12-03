# TimGM6mb 的八条实际预置记录

`presets.phdr` 是 TimGM6mb.sf2 的 RIFF sfbk → LIST pdta → phdr 前八条连续记录，每条 38 字节。源文件来自 Debian timgm6mb-soundfont 1.3-5 包，原名 TimGM6mb.sf2。记录涵盖 Flute TB、Orchestra、Brush、Jazz、TR 808、Electronic、Power 和 Room。每个名称的 20 字节都交给库保留。原有的 NUL、前后空格和零填充也参与逐字节验收。

样本遵循 GPL-2.0-only，版权为 Tim Brechbill（2004）及 David Bolton（2010）。这里仅摘录了八个预置的参数；未改动摘录内的字节。原包版权说明见 Debian-copyright，完整协议见 COPYING-GPL2。[上游历史版本](https://github.com/musescore/musescore-old/commit/90c33ef9d87b3f5ff92efd3b07d89eb455fb1fef) · [Debian 源码及原始归档下载](https://sources.debian.org/src/timgm6mb-soundfont/1.3-5/)

给提取器提供原文件即可重取。在项目根目录运行以下命令。提取器会打印原文件指纹、摘录起止位置和结果指纹。保存的原始提取记录在 evidence/extraction.json。

```sh
python3 tools/extract_presets.py /usr/share/sounds/sf2/TimGM6mb.sf2 /tmp/duet-presets.phdr
cmp data/presets.phdr /tmp/duet-presets.phdr
```

运行项目只需已附的 304 字节。复核工具另用标准库 struct 的小端布局 `<20sHHHIII` 解读全部七个字段，并验证八条记录的偏移、名称和完整重编码。
