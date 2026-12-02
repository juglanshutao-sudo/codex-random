# Runfold · 录音标记校订台

小型声音档案馆可以用 Runfold 检查 WAVE 文件中的采访标记，把标记导出为可编辑的 JSON，按采样帧校正位置和标签，再生成一份经过校验的新 WAVE。每份校订单都绑定源文件的完整 SHA-256，适合保留原始母带的工作方式。

## 快速开始

需要 Python 3.10+、64 位环境和支持创建硬链接的本地文件系统。下面的命令已在 Linux、Python 3.12.14 下验证。Python 标准库覆盖全部运行依赖。

```sh
python3 runfold.py inspect examples/reel.wav
python3 runfold.py export examples/reel.wav -o my-cues.json
python3 runfold.py diff examples/reel.wav examples/reviewed.json
python3 runfold.py apply examples/reel.wav examples/reviewed.json checked.wav > checked.receipt.json
python3 runfold.py inspect checked.wav
python3 runfold.py verify checked.wav checked.receipt.json --source examples/reel.wav
```

示例是可再生的四秒双声道测试信号。随附校订单将 ID 12 从第 8000 帧移到第 8200 帧，将标签改为 `Interviewer introduction`，并给 ID 44 补上 `Room tone`。重新打开输出时，提示点应位于 0、8200、24000 帧。音频载荷 SHA-256 的前八位应为 `0cc6d9d6`。用自己的文件时，编辑导出的 `my-cues.json`，在 diff 和 apply 命令中替换示例校订单。

## 校订单和输出

- 每行包含 `id`、`frame` 和 `label`。帧是从零起算的完整多声道采样帧。标签为 `null` 时移除标签子块，空字符串保留一条空标签。可以增加一个从未使用过的无符号 32 位 ID。旧 ID 必须保留，以免破坏注释、区段和私有元数据中的引用。
- `diff` 显示每个变动的前后值。重排 JSON 中的行保留 WAVE 内已有标记顺序。每次编辑新导出文件时，先从该文件重新导出校订单。
- `apply` 在目标目录暂存，重读临时文件的标记并核对音频散列，再通过硬链接发布。已有路径、源文件别名、悬空符号链接都被拒绝。验证错误返回 2，成功返回 0。可通过新的目标文件名再次运行。
- 不要在 Runfold 读取时改写或截断输入文件。源文件与输出必须有足够磁盘空间。输出是新建的私有文件，文件系统时间戳、权限、扩展属性由新文件决定。

## 移交与复核

将生成的 WAVE 和回执分别交给接收人。接收人可以使用新的文件名运行下列命令，无需访问制作者机器上的目录。

```sh
python3 runfold.py verify collection-copy.wav checked.receipt.json
```

回执记录母带整文件、派生文件整文件及音频载荷的 SHA-256。接收方用可信回执核对 WAVE 后会看到 `whole_file` 和 `audio`。档案员持有母带时，可以用 `--source 原件.wav` 加查 `source`。同长度的标签修改与 PCM 样本修改会得到不同诊断；结构受损的文件会报告 WAVE 解析错误。回执中的文件名只供人工识别。回执不带签名，验证结果依赖回执本身的可信来源。

## 格式范围

支持小端 RIFF32、单个顶层 `fmt ` 和 `data`、8/16/24/32 位整数 PCM。可有一个 `cue `、多个 `LIST/adtl`。支持普通 `data` 定位，两个起始偏移均为零，position 为零或与 sampleOffset 相同。读取 NUL 结尾的 `labl`；未声明编码时按 Latin-1，已声明的 `CSET` 支持 ASCII、Latin-1、Windows-1252、UTF-8。已有区段的长度参与越界检查，`note` 与 `ltxt` 的字节原样复制。

RF64、RIFX、压缩或 extensible PCM、分段波形、播放列表、含悬空引用或重复标签的文件会给出错误。`inspect` 显示 `smpl` 声明的采样循环数。仅含调音信息、循环数为零的文件可移动标记；循环数大于零时可改标签，移动现有标记会被拒绝。截断的循环表或厂商数据会报告错误。保留 XMP 等私有块的原始字节，其中重复的应用专用标记可能继续显示旧值。每个文件最多 20,000 个标记、100,000 个受扫描块，标签有效载荷总量上限 8 MiB，单条标签块上限 64 KiB，校订单上限 64 MiB。

所有原有顶层块保持顺序。对未修改的顶层块、原有非标签子块与未改动标签，复制完整头、载荷和原始填充字节。改标记后允许后续块的文件偏移改变；依赖私有绝对偏移或数字签名的工作流需要其应用另行验证。Runfold 只处理同一段 PCM 中的标准标记，不会导入 Audacity 的秒数文本、CD CUE 或同步 XMP。

## 验证与依据

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
python3 examples/make_fixture.py rebuilt.wav
cmp rebuilt.wav examples/reel.wav
```

有 FFmpeg 时测试会用 `ffprobe` 交叉读取样本的标记位置和标签。另有四份来自公开软件问题报告的真实文件完成无编辑往返，其中两份包含标准标记并实测改名、保存、重开。复现命令、需求记录、实际阅读的三个源码参照与许可见 [研发与来源](EVIDENCE.md) 和 [V3 样本结果与交接核验](evidence/field-results-v3.json)。

批次 `20261201-33f78d6c`，P05。负责人为 P05 项目作者，目录为 `runfold--33f78d6c--p05`。
