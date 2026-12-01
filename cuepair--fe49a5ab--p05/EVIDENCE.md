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

## V2 · 独立审查后修正

审查者 `/root/p14` 在 V1 快照 `4f723ba` 上复核了原始文件哈希，独立枚举了 300 组小时间轴、1,548 个候选边，最佳链与独立二维动态规划一致。实际 GOES 对照稿中，18 和 26 段的时间重合达 94.3%、88.1%，语义分别错配，却都被 V1 的疑难筛选排除。问题登记 P05-1，由 `/root/p05` 修正。审查原文见批次审查记录。

V2（脚本 SHA-256 `9132eafd53698a32e038fe78e731593a3cb4d41e393e3afb402f9e869c2f04fc`）增加首尾边界差检查、明确“时间证据”标签和整稿审核提示。GOES 尾部差异为 35,467 毫秒，队列由 20 段扩展为全部 29 段。同时兼容了 NASA 第 33 条的首行空白排版，原样保留首行空格和换行，并继续拒绝真正的空字幕。两份同片字幕从 V1 解析失败变为 113 对 113 条，全部 113 段均有充分的时间重合。9 个测试通过。剩余不足是校对员发现具体错配时缺少更正通道。

## V3 · 人工校对与可复用决定

加入 `--pin` 固定连续的原文件位置范围，允许多对多，跨越确定块的自动候选会被排除。固定区块保存原时间及实测交并比。通过 `--pins-from` 重开已有决定，用原始文件哈希检查版本与轨道顺序。旧 V1 报告在当前 `show --review-only` 中也会提示整轨偏差。与 Subtitle Edit 的预览校对、Helsinki-NLP 的锚点工作流相比，用户现可把已确认的对照段保留下来，并继续核对其余区间。它仍需操作者自行阅读原文和译文。

作者在最终脚本 `039239674417100d87724306f49505328bd07e3a17a7c879dc7ae677a52f83fe` 上复跑 11 项测试。门廊范例保存并复用 `--pin 5:5` 时报告逐字节相同，未确认的两条声音提示继续进入审核队列。GOES 的第 28 条英、西语都在讲 NOAA 发射首颗地球同步卫星。给整个报告增加 `--pin 28:28`，该段的时间 IoU 为零，标记为编辑确认；两轨完整保留全部 33、31 条，自动处理的其他块仍需复读。NASA 同片样本重开保持每轨 113 条，第 33 条的起始空格与换行实测保留。

| 实际输入 | 自动段数 | 时间充分 / 时间较弱 / 单侧 | 疑难筛选 |
|---|---:|---|---|
| 门廊（原创英中） | 5 | 2 / 1 / 2 | 3 段 |
| NASA Snack Time（同片英西） | 113 | 113 / 0 / 0 | 0 段 |
| NASA GOES-R（分开配音） | 29 | 9 / 17 / 3 | 全部 29 段 |

Snack Time 的输入字节哈希依次为 `b05e7c5cde465012d8242c2373570870c5d62f2cefe750ce7fa60eb58c662ab7` 和 `471e0a43afec861f1f1ee86b13c819698be354ee566c2e69742a26925b194b10`。对照组下载与复现命令如下。新建输出文件名可多次保存校对版本。

```sh
base=https://svs.gsfc.nasa.gov/vis/a010000/a010900/a010936
curl -fLO "$base/GOES-R_101_Final.en_US.srt"
curl -fLO "$base/Final_GOES-R_101_VO_Spanish.es_US.srt"
python3 -B cuepair.py align GOES-R_101_Final.en_US.srt Final_GOES-R_101_VO_Spanish.es_US.srt --pin 28:28 -o goes-reviewed.json
python3 -B cuepair.py show goes-reviewed.json --review-only
python3 -B -m unittest -v
```

同一时间范围内两种语言仍可能讲不同内容，两轨首尾一致也可能在中段局部偏离。全片 113 个时间匹配并不构成翻译语义正确率。构造大量同时显示的字幕会增加候选数量，算法内存按候选总量增长。实现、范例和测试为原创，实际使用的能力为 Python 标准库、命令行测试、网页检索与 curl；外部参考实现未复制，影片字幕只在临时目录中核验，授权以各来源说明为准。
