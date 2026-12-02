# 口述影像留白排程

给教学视频的口述影像撰稿人与录音编辑。输入对白和关键音效的时间码，以及按剧情排列的候选台词。工具在各自的画面窗口中安排完整录音，优先保住重要画面，并给落选句列出可用时长与冲突来源。

原创示例是一节 35 秒的读图课。开场仅有五秒留白。描述纸图平放需要 2.730 秒；交代两条路在红点相交、手指选择左路，分别需要 1.850 秒和 1.980 秒。三句合计超过空档，排程保留了后两条。全片排入六条、重要度合计 43。直接阅读 [带时间码的录制与改稿单](evidence/demo/session.txt)，或试听[按排程合成的描述声轨](evidence/voice/map-description.mp3)。音频仅包含口述，静默部分留给原声，文本提供完整等价内容。

## 运行自己的录制会话

需要 Python 3.10 及以上。进入本项目目录运行，无需安装包、联网或注册服务。

```sh
python run.py evidence/voice/map.json --protect demo/dialogue.vtt --protect demo/sound.vtt --out my-session
```

1. 从剪辑时间线上导出对白、关键音乐或必须保留的环境声所在区间，存为一个或多个 UTF-8 WebVTT。每条提示的整个起止范围都会受保护。来源保留输入轨序号、文件名、提示序号、可选 ID 和原文。想留呼吸或混音余量时，在标记中包含所需余量。
2. 准备脚本 JSON。下方为一条可直接读取的示例。所有时间用整数毫秒，区间包含起点、截止于终点。每个窗口指允许听到该描述的可见画面。顺序以数组为准。用试读或录音测得的长度填写 duration_ms；权重是编辑自己定义的非负整数，数值越大越优先。id 在脚本内唯一。
3. 将命令中的三个输入路径换成自己的文件。每个保护轨单独写一次 `--protect`。如果全片可录，提供一个仅含 `WEBVTT` 文件头的轨道。每次指定新的输出目录。

```json
{
  "duration_ms": 35000,
  "lines": [
    {"id": "镜头二", "text": "两条路在红点相交。", "start_ms": 3000, "end_ms": 9000, "duration_ms": 1850, "weight": 8}
  ]
}
```

## 录音员和撰稿人各取什么文件

| 文件 | 用法 |
| --- | --- |
| [session.txt](evidence/demo/session.txt) | 直接用屏幕阅读器或文本编辑器阅读。先报录制顺序，再列出落选句、涉及的保护提示，以及保留现有排程时还能容纳的毫秒数。 |
| [recording.tsv](evidence/demo/recording.tsv) | 将 UTF-8 制表符分隔表按文本导入表格。每条含源脚本标识、描述轨编号、开始和结束、配音长度和台词。多行台词使用 CSV 引号。 |
| [description.vtt](evidence/demo/description.vtt) | 导入支持 WebVTT 的编辑器或作为 HTML 视频的 descriptions 轨。它的内容是定时文字。播放器的语音呈现能力因环境而异。 |
| [plan.json](evidence/demo/plan.json) | 供下游自动化使用。包含所有已排、落选、保护段来源与补集。longest_alone 忽略其他候选句，longest_keep_selected 固定本次其余已排句的实际位置与叙事次序。两个长度都允许为零。 |

例如 s06 自身窗口内最长连续静默为 900 毫秒；下一条 s07 已定在 18.100 秒，使原来较长的后半段不能再容纳 s06。保持录制单时，可用的最佳片段为 16.300 至 17.000 秒，须将 3.885 秒录音缩短到 0.700 秒以内。若把别的已选句挪动，或更改顺序与权重，需重新排程。

## 决策和规模

算法先合并叠置或首尾相接的保护段，再求空档。对脚本的每个前缀，同时考虑跳过本句和接纳本句。对固定的已排前缀，越早放下本句，为之后保留的可用时间越多。在相同或更早结束的状态已取得更高或相同的“权重、条数”时，可以删去被支配状态。最终先最大化总权重，其次最大化条数，再选相同成绩中最早结束者。三项目标相同的多种排法使用稳定的遍历顺序选取一份。未对语义价值、配音表现或听众偏好评分。

若有 N 条候选、G 个空档，前沿最大宽度为 F，当前实现的时间上界为 O(NF(G + log F + log G))，回溯节点空间上界为 O(NF)，另需保存输入、空档与输出。前沿可能随可达结束时刻增多，长片建议分章节使用并显式标记章节边界。原始运行中 60、180 和 360 条的五次中位耗时依次为 2.18、20.80、90.38 毫秒，数据仅对应所附的合成教学时间线和当前运行环境。[规模试验明细](evidence/v1-scale.csv)

## 核验与重现

```sh
python -m unittest -v
python check_optimality.py > my-trials.csv
python benchmark.py > my-scale.csv
```

300 个固定种子的小型时间线逐例与独立的逐毫秒穷举求解器比较总权重、条数和最早结束。三项全部相同。前置手算反例的最优为 4 分、两句；按次序能排就排得到 3 分、一句。随机样本中 32 例的贪心三项目标较差。CSV 中种子 −1 即手算例。单元测试另外涵盖零空档、精确贴边、重叠保护、同窗竞争、空脚本、错误时间、重复 ID、WebVTT 的多行及字符转义、已有输出目录保护和完整示例回放。[试验设计](docs/v0-protocol.md) · [逐例数据与时间](evidence/v0-trials.csv) · [测试输出](evidence/tests-v1.txt) · [迭代记录](docs/stages.md)

示例源文件是 [对白轨](demo/dialogue.vtt)、[关键声音轨](demo/sound.vtt) 和[实测脚本](evidence/voice/map.json)。原始时长取 16 kHz 单声道 PCM 的采样点数，计算时向上取整到完整毫秒。[逐句采样点数](evidence/voice/voice-measurements.json)

可选的声音重建需要带 flite 和 libmp3lame 的 FFmpeg，采样声音为 slt。本次在 Python 3.12.14、FFmpeg 7.1.5 上运行。配音文本和时窗见 demo_voice.py。工具版本或合成器不同可能导致时长与压缩文件变化。常规排程仅需 Python。

```sh
python demo_voice.py my-voice
python run.py my-voice/map.json --protect demo/dialogue.vtt --protect demo/sound.vtt --out my-new-session
```

## 制作依据和交付边界

| 外部依据 | 它解决的制作问题 | 本工具如何衔接 |
| --- | --- | --- |
| W3C WAI 的视觉信息描述指南 | 有足够停顿时可添加描述，停顿不足时可采用扩展口述；文中提供文本描述轨示例。 | 将正常播放速度下可容纳的描述导出为 WebVTT，为其余句给出毫秒缺口。扩展播放、重剪与插入冻结帧需在剪辑系统处理。[Description of Visual Information](https://www.w3.org/WAI/media/av/description/) |
| DCMP 的口述影像撰稿人工作记录 | 从业者在自然停顿中插入口述，并记述实际受众对遮盖叙述的反馈。 | 编辑可分别导入对白和声音标记，逐条回查原始提示。来源提供定性需求线索，没有给出本工具的用户试验数据。[A Day in the Life of an Audio Describer](https://dcmp.org/learn/277-a-day-in-the-life-of-an-audio-describer) |
| W3C WebVTT | 规定时间提示、文本与跨工具交换语法。 | 支持本地时间轴、可选标识、时间行设置、多行文字和 UTF-8 BOM；NOTE、STYLE、REGION 块略过。分段流的时间映射需在导入前转换。导出文字会转义标记字符。[WebVTT](https://www.w3.org/TR/webvtt1/) |

本工具处理给定的标注与录音长度。撰稿人负责描述准确性、优先级、自然停顿、片长和复听；需延长视频、拆句、重录或调节语速时，更新输入后创建新会话。源声音频分析、自动镜头识别与专业配音均需另行制作。原创代码、教学场景、台词及示例排程按 [MIT](LICENSE) 授权。FFmpeg 与 Flite 仅作为可选外部程序调用，本项目未分发其程序或语音模型。

### 保住指定台词，重排其余录音

编辑指定一条必须读出的教学信息时，可重复使用 `--require ID`。排程器保留全部必录条目，并在可行解中依次优化重要度、条数、完工时间。未知 ID 或互不兼容的必录集合会显示错误，输出路径保持可用于更正后重试。

```sh
python run.py evidence/voice/map.json --protect demo/dialogue.vtt --protect demo/sound.vtt --require s01 --out my-required-session
```

[查看包含 s01 的实际录制单](evidence/required/session.txt) · [独立评审及复验记录](reviews/review_tools.md)

[最终独立复验与首轮问题记录](reviews/README.md)
