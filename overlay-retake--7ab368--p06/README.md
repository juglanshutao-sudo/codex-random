# 有声书补录单

交给录音编辑的 EPUB 改版工具。输入旧版有声 EPUB 和新版纯文字 EPUB，按新版书脊顺序交付可重开的部分配音草稿，以及逐段的复听和补录清单。适合经过文字校订、段落改名或少量拆分的有声教材。

## 操作

需要 Python 3.10+ 和 lxml。已安装 lxml 时可离线运行。原书和新版均保持只读。以下命令从本目录运行。

```sh
python -m pip install -r requirements.txt
python retake.py examples/narrated.epub examples/revised.epub my-job
python tests/verify.py
```

1. 打开 `my-job/pickup.csv`，过滤 `RECORD` 录制新版文字。含多个候选的片段按候选分别占行，以 `new_anchor` 为工作单元。
2. 过滤 `REVIEW`，按旧锚点、音频文件和起止时刻复听。打开 `report.json` 查看一段的所有候选与未被采用的旧片段。`REUSE` 行列出认定理由。
3. 在支持 Media Overlays 的阅读器中打开 `draft.epub`。只将已确认自动复用的段落挂接到音频；待复听及待录段仍显示新版正文。可在 Tobi 等编辑器补齐后进行发行校验。
4. 两章标题有重名、缺失或改名时，提供显式对应，例如 `{"EPUB/revised-1.xhtml":"EPUB/old-1.xhtml"}`，以 `--chapters chapters.json` 重跑到新目录。路径为 EPUB 内部路径。哈希可在报告中核对。

[样本旧书](examples/narrated.epub) · [样本新版](examples/revised.epub) · [样本草稿](evidence/v1-demo/draft.epub) · [录音清单](evidence/v1-demo/pickup.csv) · [逐段依据](evidence/v1-demo/report.json)

## 拾音实例

示例是两章原创的港口观察笔记。包含实际合成英文朗读、消失的旧 ID、1.5 改 15、两个相同提示语调换、一个录音拆成两句和新增加的指令。14 段中 8 段直接迁移，保留 9.545 秒；2 段补录、4 段需要复听。相同章节标题唯一时建立章间配对，章内先建立同文且无交叉的唯一锚点，再看两个锚点之间的重复句是否仍只有一个有序候选。文字保留标点及数字，仅压缩空白。角色和语言有差异时须复听。拆分的原始片段向每个新句提供同一组参考时间，不生成猜测时标。

## 依据与边界

- Tobi 的操作手册记录了已有 Media Overlays 再导入以及逐书脊子项目编辑的工作方式。本工具交付跨版本核对和供继续编辑的草稿。[DAISY 操作手册](https://daisy.org/guidance/info-help/guidance-training/daisy-tools/tobi-creating-or-modifying-epub-media-overlays/)
- 按 EPUB 3.3 第 9 章，为每个部分覆盖的 XHTML 写回 manifest 的 media-overlay 关系，用 par 连接新版文字与原录音 clip，写入各 overlay 及全书总时长。[W3C EPUB 3.3](https://www.w3.org/TR/epub-33/#sec-media-overlays)
- EPUBCheck 对包体和规范进行一致性验证；本项目另用 ZIP 和另一套 XML 解析器读回草稿，对照新锚点、播放顺序、音频字节及时间字符串。当前环境未运行 EPUBCheck。编辑应在发行前进行听审。[EPUBCheck](https://www.w3.org/publishing/epubcheck/)

同类的单书时轴工具和据 WAV 时长编排章节的工具不涉及跨版校订。这里的交付对象是旧声段在新版具体位置的使用依据。需求依据为 DAISY 已公开的编辑交接流程；尚无真实编辑部试用记录。

输入限同一作品、未加密未签名、单 rendition、资源位于包内的 EPUB 3。书脊为 XHTML，旧 SMIL 的每个 par 提供单一文字锚点及完整 MP3/M4A 区间。处理的新版单位为叶级段落、标题、列表项、引文、单元格、说明、定义和预格式块。直接置于 div、混合容器空隙或独立图片中的内容超出此版覆盖。分叉读序、一个 SMIL 引用多文件、嵌套发音模型、实际音频辨词和音频真实长度校验均需外部编辑。旧版 SMIL 时间已在制作时校准是本工具的前提。ZIP 解压后总文件限 512 MiB。

## 复现与材料

`python examples/make_books.py` 用 FFmpeg 的 flite 滤镜按句生成音频，按 PCM 样本数制作 SMIL，最后编码 MP3。仅重新制作夹具需要 FFmpeg 和 flite。项目使用 MIT 许可，示例文字及包文件可按 CC0 使用；英文声音为本地 Flite slt 模型合成。未嵌入外部出版物内容或人声录音。[Flite](https://github.com/festvox/flite) · [许可](LICENSE) · [迭代与试验](ITERATIONS.md)

