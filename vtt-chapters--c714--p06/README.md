# 音书章节账本 · Chapterbook

把按录制顺序排列的 PCM WAV 和全书章标，编译成可随音频复制的 SMIL 朗读序列。音频制作人可以从一章的起点追到具体音卷里的采样帧，再从发行目录回读，查出丢失、重叠、错序或遭改动的片段。

## 运行示例

需要 Python 3.11 或更新版本。编译、校验、测试都只用标准库。进入本目录后运行以下命令。编译会写入一个新目录。

```sh
python3 chapterbook.py compile demo/book.json my-edition
python3 chapterbook.py verify demo/book.json my-edition
python3 -m unittest discover -s tests -v
```

样书 *The Sounding Line* 是一段约十秒的原创英语合成朗读。第二章从第一卷中途开始，经过完整第二卷，读到第三卷结束。第三章位于第四卷的首帧。随附可直接复核的[样书章标](demo/book.json)、[SMIL](demo/edition/book.smil)、[章节跳转表](demo/edition/navigation.tsv)、[逐段账本](demo/edition/ledger.tsv)与[原始录音](demo/recordings/)。

## 自己制作

将 WAV 路径按播放顺序列在 `tracks` 中。相对路径以清单位置为基准。`start` 是从第一卷起点开始的秒数，接受十进制或引号内的精确分数。每章持续到下一章，末章持续到录音结束。

```json
{
  "title": "潮声日记",
  "tracks": ["卷一.wav", "卷二.wav"],
  "chapters": [
    {"start": "0", "title": "序"},
    {"start": "24.875", "title": "码头"}
  ]
}
```

### 从 Audacity 导入

在 Audacity 的标签编辑器中导出标准 UTF-8 标签文本，每行为“起点秒数、终点秒数、章名”，列间为制表符。清单保留 `title`、`tracks`，将 `chapters` 数组换成 `"labels": "labels.txt"`。可直接复用[范例清单](demo/book-labels.json)和[标签文本](demo/labels.txt)。

```sh
python3 chapterbook.py compile demo/book-labels.json from-labels
python3 chapterbook.py verify demo/book.json from-labels
```

点标签的起止相同。区域标签应连到下个章标，最后一个区域应到书尾，允许 Audacity 导出六位小数发生的半微秒舍入，且偏差不能超过半帧。点标签和连续区域可混用。频谱扩展行、未命名标签和未覆盖整章的区域会报告出错行号。

### 帧和发行目录

首章从 0 开始。章标严格递增且早于书尾。内部使用各文件真实采样帧数除以其采样率，累计为有理数。对落在两帧之间的章标取距其最近的帧，半帧平局向后取。边界归下一卷；取整后会产生空章时，命令报出章节序号。不同采样率、声道数和 PCM 位宽的音卷可混用。

输出目录里的 `media/` 包含逐字节复制的 WAV；随目录搬迁后相对地址继续有效。`book.smil#ch-0002` 等锚点对应章序。每次校验都重新读取源清单、实际 WAV、发行目录 SMIL 和两份 TSV。它核对音频内容哈希、播放顺序、帧覆盖、整书长度及跳转。账本的 `end_frame` 是区间外第一帧。分数字段保留精确值。SMIL 以纳秒十进制表达文件内时钟，校验时复原原帧。退出码 0 表示成功，2 表示输入、输出或一致性错误。目录已存在时请另选输出名。

本工具产出面向出版制作流程的 DAISY 风格 SMIL 片段及索引。完整 DAISY 发行还需要 NCC、出版元数据、文本同步以及针对目标阅读器的验收。这里验证的是生成片段的实际帧账，而非整本 DAISY 认证。WAV 解码范围以当前 Python 的 `wave` 模块为准，压缩音频请先转为 PCM WAV。读写时间与音频总字节数成正比，发行目录需容纳一份完整媒体副本。

[需求与技术参照](docs/references.md) · [阶段记录](docs/iterations.md) · [CLI 与 FFprobe 证据](evidence/v1-cli.txt) · [测试结果](evidence/v1-tests.txt)

[独立审查、反例与复验记录](docs/independent-review/README.md)
