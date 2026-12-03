# Cue Ancestry · 字幕时间谱

> V3 交付记录 · [独立复验与冻结源码](../_lab/batches/20261202-2a9598eba2c8/acceptance/P10.md) · [批次展页](../_lab/batches/20261202-2a9598eba2c8/index.html)

字幕交换时，某条台词明明写在文件里，为什么在第 70 秒才出现？把 TTML 交给字幕时间谱，可以取得播放器可读的 WebVTT，按台词追查起点、终点和约束它的容器。全程离线，运行需要 Python 3.10 或更高版本。

[打开录音棚演示](evidence/studio/index.html) · [查看导出的字幕](evidence/studio/subtitles.vtt) · [查看 AndroidX 报告样例的精确清单](evidence/issue-3246/trace.json)

## 试用来源追踪

[直接查看 C0004 的起止来源](evidence/studio/index.html#C0004)。从“顺序前驱 · 终点”进入 `div #headphones`，再选“决定组终点的子项”即可看到 **C0003 右侧耳机**。回到 C0004，点击“祖先上界 · 终点”可确认 `div #studio` 的 8 秒限制。浏览器的返回键可逐步回溯，窄屏在“返回字幕目录”处重新选句。

每个时间点同时给出毫秒时钟和精确秒数。00:00:15.502 对应 7751/500 秒；并行组中两个子项同刻结束时，两条支路都会列出。使用键盘可通过 Tab 和 Enter 选句。独立的 HTML 含全部内容和样式，无需登录或请求外部资源。

```sh
python -B cue.py demo /tmp/cue-ancestry-demo
python -B cue.py inspect /tmp/cue-ancestry-demo C0004
```

## 用自己的 TTML

在本项目目录运行下列命令。第二个路径是要创建的新目录。打开其中的 `index.html`，选中某句即可查看其原点和上界；把同目录的 `subtitles.vtt` 作为视频的文本轨道，或用 `inspect` 重开其中的 `trace.json`。

```sh
python cue.py export examples/studio.ttml /tmp/studio-cues
python cue.py inspect /tmp/studio-cues C0004
```

样例的第四句“录音结束。”起于 **16.002 秒**。录音棚段落从 10 秒开始，前两声道并行组的末句在 15.502 秒结束，再加 500ms 的段前留白。段落原定持续 4 秒，录音棚容器已在 18 秒结束，因此字幕在 **18 秒**消失。第五句的可显示时长为零，清单保留它被省略的缘由。根据导出编号定位原 XML 时，路径的序号按同类型兄弟元素从 1 开始计数。

## 计算和输出

- 默认 `par` 的子元素共享父起点。`seq` 的首项也使用父起点，后续元素以紧邻前项的有效终点为原点。`begin` 和 `end` 加在原点上，`dur` 加在本节点的开始时刻上。
- 显式 `end` 和 `dur` 竞争时取较早者，再与祖先上界求交。无显式终点的容器从子项推导结束；并行组取最晚一项。无定时文本的活动区间跟随其外层包含关系。无终点且找不到有限外层约束的字幕会报错，并给出 XML 路径。
- 清单保存原始时间属性、逐节点原点、限制来源、未截断的结束候选、精确秒数、导出状态和输入 SHA-256。每个有理数用字符串表示，例如 `8001/500`。输出目录一起复制后仍可离线查看。
- WebVTT 每个边界就近取毫秒，半毫秒向上。相邻字幕的同一边界得到相同结果。投影至同一毫秒的正时长段落记作 `below-ms`，不写入 VTT。完全超出父界的 `outside` 行分别记录期望的开始和可用的上界，这时上界可能比开始早。零时长记作 `zero`。
- HTML 和 VTT 按纯文本转义。WebVTT 依时间排序；来源清单依原文排序。输出使用新目录，写完三件文件才一起交付，遇到已存在的目标目录会退出并保留原件。

## 支持范围

接受 TTML 命名空间 `http://www.w3.org/ns/ttml` 的独立媒体时间文档。支持 `body/div/p` 嵌套、`body/div` 上的 `seq/par`、无定时行内 `span` 和 `br`。段内空白折叠，空白行略去。整个文档（含 head 样式表）出现非默认 `tts:display`、`tts:visibility`、`tts:opacity` 时，导出失败并报告 XML 路径。即使该样式未被使用，也会拒绝；接受的显式属性值分别为 auto、visible、1。颜色、样式、布局与区域位置仅用作源文件信息，导出的台词记录文字时间。检查针对这里列出的提取范围，无整份 TTML 配置文件的合规性判定。

时间可写作 `hh:mm:ss[.fraction]`、`hh:mm:ss:ff[.subframe]` 或带 h、m、s、ms、f、t 单位的非负数。有效帧率包含 `frameRateMultiplier`，tick 按显式频率或 TTML 默认规则。提供的输入轮廓只覆盖常规秒 00–59，最长 8 MiB，最多 64 层嵌套。不支持的时基（clock、smpte）、时间属性位置、段内定时、条件显示、动画、图片、xml:space=preserve 和 DTD 会给出错误。封装媒体的分段偏移量需要在进入本工具前处理。

## 真实案例与三项参照

|参照|具体行为|本项目采用的验收方法与差距|
|---|---|---|
|[AndroidX Media #3246](https://github.com/androidx/media/issues/3246)|报告展示同一组时间移到外层 div 后，提取回调中缺失字幕。关联修复已经合入。|按报告的两句台词和时间重建文档，再与把时间写在 p 上的对照文档比较。两种写法得到逐字节相同的 VTT。本项目交付交换文件与来源记录，未在 Android 设备上运行。|
|[W3C TTML2 §12 与附录 I.2](https://www.w3.org/TR/ttml2/#time-expression-semantics-media)|序列以前项活动终点作原点；时间表达式使用有效帧率、子帧率和 tick 率。|把规范示意落实为有理数，用非整数帧率和未声明 tickRate 的两条分支测试。支持范围集中于段落级媒体定时。|
|[Shaka Player 的 TTML 解析器](https://shaka-project.github.io/shaka-player-release/docs/api/lib_text_ttml_text_parser.js.html)|解析器区分顺序容器，并把媒体文本变成可播放的 cue。|本工具同样验证可播放的导出，另外让交换人员在原 XML 不在手边时仍能重开每项原点和结束约束。本工具不渲染 Shaka 所处理的播放器布局和样式。|

## 作者验证

```sh
python -B v0.py
python -B -m unittest -v
python -B cue.py export examples/issue-3246.ttml /tmp/issue-3246-cues
ffprobe -v error -show_entries packet=pts_time,duration_time -of csv=p=0 /tmp/issue-3246-cues/subtitles.vtt
sha256sum -c docs/v3.sha256
```

V0 的段落时间直接提取命中 0/2，继承父时间后还原两段。V1 的样例由 FFprobe 回读到 69.583 秒起、持续 1.542 秒，以及 87.208 秒起、持续 1.625 秒。V1 的冻结清单与当时版本 6b0d7bf 对应。FFprobe 仅用于交叉检查，非运行依赖。[V0 原始输出](evidence/v0.txt) · [V1 测试输出](evidence/v1-tests.txt) · [FFprobe 回读](evidence/issue-ffprobe.json) · [阶段记录](docs/iterations.md)


V3 的 15 项测试包含同时到达组终点、旧版清单重开、空容器、竞争时间约束和已存演示逐字节重建。两种视口均操作了前驱、子项、父界与下载。重跑浏览器检查需要 Python Playwright 和 Chromium。

```sh
python -B verify_ui.py /tmp/cue-ancestry-views
```

[桌面截图](evidence/v3-views/desktop.png) · [窄屏截图](evidence/v3-views/mobile.png) · [浏览器操作结果](evidence/v3-ui.txt) · [评审外部样例的作者复测](evidence/v3-external.txt) · [V3 测试输出](evidence/v3-tests.txt) · [四种布局比较](docs/design.md)
