# 无声放映 · Foley Room

给一段无对白场景编排时间和空间。编辑 JSON 声谱里的拟音、强弱、声像或前后关系，然后把整场导出为双声道 WAV。项目包含原创声剧《末班渡船的钥匙》（6.70 秒）和《失物窗口》（3.72 秒）。

- [试听渡船](evidence/ferry/master.wav) · [编辑声谱](scores/last-key.json) · [查看制作时间线](evidence/ferry/timeline.json)
- [试听窗口](evidence/window/master.wav) · [编辑声谱](scores/lost-ticket.json) · [查看制作时间线](evidence/window/timeline.json)

在装有 Python 3.10+ 的电脑上，进入此目录执行：

```sh
python foley.py scores/last-key.json take-01
python -m unittest -v
```

用任意 WAV 播放器打开 `take-01/master.wav`。将声谱中 `door` 的 `ms` 从 930 改为 1600，在另一个新目录重新渲染；门轴的后半段拉长，依赖它的锁舌、纸条、汽笛和答铃自动推迟，起点固定的雨层仍按原时长结束。每次输出包含声谱副本，读回 PCM 摘要可核查使用的母带。

## 如何写声谱

顶层有标题、32 位非负整数种子和 cues 数组。每行声明唯一小写 ASCII id、voice 及正整数毫秒长度 ms。七种声音分别是 rain（连续雨幕）、foot（落脚）、hinge（门轴）、bell（非谐振铃）、latch（碰锁）、paper（翻纸）、whistle（远笛）。使用 at 指定绝对起点，或用 from 引用另一行的 id.start 或 id.end，offset 可正可负，单位毫秒。允许引用写在后面的事件。gain 为线性振幅 0 到 2，默认 0.7；pan 从 -1 左至 1 右，默认居中，pan_end 可改变结束位置。所有 cue 都可重叠。还原固定种子、相同输入和运行环境可得到相同 PCM。

编译器先解析依赖，报告循环链、悬空引用、非法控制值和越界时间，再把每毫秒映射为 24 帧。序列按起帧和 ID 排序。每条拟音使用独立的稳定散列种子；更改无关 cue 的顺序不会重置已有声部。各声部用指数包络、噪声、模态振动和受控频率变化合成，以等功率声像混音。总线峰值超过 0.94 时施加单一增益，输出 24 kHz、16 位立体声 PCM。制作清单包含所有起止帧（结束帧排他）、初始峰值、总增益及 PCM 摘要。最多 256 条 cue，最长 60 秒，所有声部总时长不超过 240 秒。

## 参照和需要

为已知情节制作声音时，作者需要对齐动作、叠加环境声、修改前段后重新输出。批次调研于 2026-12-01 阅读了 Audacity 的多轨混音说明、Csound 的声音合成工作流以及 SCAMP 的事件时间编排说明。这里专注可版本化的文本编辑和自带无需采样许可的声源。实际核验涵盖重叠声部、转场依赖、同一母带的可再生性；没有测量与多轨编辑器相比的用户工时。未实现录音输入、插件、实时操控或听觉响度归一化。[Audacity](https://github.com/audacity/audacity) · [Csound](https://github.com/csound/csound) · [SCAMP](https://github.com/MarcTheSpark/scamp)

## 验证与来源

P14，负责人 /root/p14，批次 20261201-62de97。V0 将一段 100 毫秒的冲击声导出，独立回读采样数和单边声像。[原始测量](evidence/v0.txt)

V1 提供从声谱、引用解析、七种声音、混音到可重开的导出包。四项测试检查依赖、环与坏引用、声像和高重叠时的峰值、生成文件回读。两份示例共有 15 个事件。Chromium 播放探针将两个母带解码接入 AudioContext.destination，等待真实时钟播放结束并抽样声压峰值。环境中没有人工耳机试听数据，无法据此评价音色喜好。[测试输出](evidence/checks.txt) · [播放测量](evidence/browser-playback.txt)

代码、声谱与程序声源均为本项目原创，未打包第三方采样或第三方代码。核心渲染器无第三方依赖。

## 分轨校对与剪辑比对

V2 针对 P14-1 增加按 cue 导出的分轨。需要单独听门轴和锁舌时运行下面的命令。每份 WAV 保留母带的完整时钟、双声道、静音边界和同一个母带增益。分轨采用 32 位 IEEE 浮点 WAV，可保留叠声相消前的瞬态余量；母带仍为 16 位 PCM。使用能读取浮点 WAV 的播放器或音频工作站。将分轨从第零帧开始以单位增益叠加即可重新混音。

```sh
python foley.py scores/last-key.json rehearsal --stem door --stem iron
python foley.py scores/lost-ticket.json window-tracks --all-stems
```

V3 为每个事件加入总线前绝对峰值和场景内峰值帧。编辑一份声谱的 door.ms 后另存为 long-door.json，再渲染第二次。比较器按 ID 对齐两份新版时间线，列出直接改动的控制值、起止帧偏移、应用各自母带增益后的峰值变化，以及新增和移除的 cue。修改门轴时长 930 → 1600 毫秒后，锁舌与其后续三项均顺延 16080 帧，固定雨幕的起点未动。这是编辑影响清单；数值描述采样峰值，主观响度仍需试听。[实测差异](evidence/door-edit.json)

```sh
python foley.py long-door.json long-take
python compare_takes.py rehearsal long-take
python -B -m unittest -v
```

用两份原创声剧分别导出全部 9、6 条分轨并独立读回、重组。两部作品的最大差值均为 1 个母带 PCM16 量化单位，测试检查每条分轨的静音起止、全局帧数、双通道叠加和未知编号退出。[测试与重组结果](evidence/checks-v3.txt) · [FFprobe 读取实测](evidence/stem-codec.json)

## 最终验收

V3 代码版本 `ceaeb2d3ed05` 已完成独立复验。两部原创声剧可编辑、独奏与分轨。9/6 轨重组逐样本误差均至多 1 个 PCM16 量化单位。 [初审、修正与复验记录](reviews/README.md) · [项目元数据](project.json)
