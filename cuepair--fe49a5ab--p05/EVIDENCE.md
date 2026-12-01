# CuePair · 研发与复现记录

2026-12-01，普通实用软件。验证目标是形成供译者复读的离线双语校对稿，在字幕条数不等、同轨重叠、单侧声音提示和编号重复时，维持原始顺序与可追溯性。关键难点为分段不一致时的全局配对与同时显示造成的歧义。只有时间信息时，真实语义对应关系仍需人工确认。

## 需求与参照

- 实际阅读了 Subtitle Edit 的 Merge Two Subtitles 使用文档。翻译模式加载原译文并让操作者预览，独立文件按时间重叠配对。由此推断，一份保留原编号、能单独查看疑难段落的文字稿可服务相近的校对流程。此依据属于公开工作流，没有访谈或市场规模数据。[Subtitle Edit](https://github.com/SubtitleEdit/subtitleedit/blob/main/docs/features/merge-two-subtitles.md)
- 实际阅读了 Helsinki-NLP subalign 的参数、词典锚点和 mt2srt 两节。该工具可估算两轨比例与偏移，并处理译句与时间段的分合。CuePair 的输入假设是已有相同时间轴；比较重点为相邻分组、缺项保留和结果复核。未运行其 Perl 系统。[Helsinki-NLP/subalign](https://github.com/Helsinki-NLP/subalign)
- 实际阅读了美国国会图书馆 SubRip 的结构、编码、换行与多行文字记录。CuePair 保留两轨文字、标签及原编号，明确接受 UTF-8 和常规双行头格式。没有实现该文献列出的所有非主流 SRT 变体。[SubRip format](https://www.loc.gov/preservation/digital/formats/fdd/fdd000569.shtml)

## V0 · 分组原型

先运行可执行的分句反例，最初因模块不存在而失败。实现交集候选与最大权单调链后，四个预期块逐一相同，分别是 1:2、2:1 和各侧独有的一句。该测试可用 `python3 -B -m unittest test_cuepair.Mapping -v` 重跑。剩余问题是输入格式兼容性、持久化和真素材互操作。

## V1 · 读入到校对稿

脚本 SHA-256 为 `8d777021c777a48fdde496490f5380f7e7a625252ec213cec32dd0673b76075d`。用 Python 标准库实现 UTF-8 SRT 解析、确定性分组、逐条来源记录、通过临时文件和原子硬链接保存以及离线重开筛选。门廊实例实跑输出五段，其中三段进入校对队列。七个测试通过，涵盖 27 个时间偏移组合对照穷举最佳链、输入错误、毫秒边界、Unicode、重开、模拟写满与八个写者争用同一目标。

### 真实素材

NASA GOES-R Resource Reel 提供英语和另行配音的西班牙语视频。原样下载附带的两份 SRT；33 条英文与 31 条西语组成 29 段，20 段需复核。在尾部，第 33 条英文谈天气预报而第 28 条西语谈卫星发射，时间 IoU 却达 88.1%。这是针对时间轴前提的反例，不可将时间分数解释为翻译质量。两轨 SHA-256 如下。[NASA SVS 10936](https://svs.gsfc.nasa.gov/10936/)

```text
cc8b2bd2a60bc12c1833b07b91f71ac96461ecb81520907b09be37a5d0814c49  GOES-R_101_Final.en_US.srt
f205c38e21defbe11765184bf887d44e23d634edb65e8f0f10f1f024a0e87aff  Final_GOES-R_101_VO_Spanish.es_US.srt
```

NASA 的另一部短片 Snack Time with NASA 为同一西语影片提供英、西语字幕。原始英文第 33 条的时间行与文字之间有只含空格的一行。V1 在原文件第 137 行报错。下轮需要在保留内容的同时区分此种排版和真正的空条。素材仅作验证，仓库不分发 NASA 的文本或影片。[NASA SVS 13910](https://svs.gsfc.nasa.gov/13910/)

```sh
base=https://svs.gsfc.nasa.gov/vis/a010000/a013900/a013910
curl -fLO "$base/Food_and_Drink_ceviche_English_captions.en_US.srt"
curl -fLO "$base/Food_and_Drink_ceviche_Spanish_captions.es_US.srt"
python3 -B cuepair.py align Food_and_Drink_ceviche_English_captions.en_US.srt Food_and_Drink_ceviche_Spanish_captions.es_US.srt -o ceviche.json
```
