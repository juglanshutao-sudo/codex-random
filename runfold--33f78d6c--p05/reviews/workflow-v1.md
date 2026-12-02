# P05 Runfold 独立工作流审查

审查人 `/root/workflow_review`，未参与实现。以 `git archive 2500e5f3817b4f36f75f4327e4429e25751711f2` 导出该项目，在独立临时目录用 Linux、Python 3.12.14 和 ffprobe 实测。结论为主流程成立，一处支持范围错误待修订。

## 使用结果

档案员需要查看、校订现存录音的 cue，并交付可在其他程序打开的新母带副本。直接从 FADGI 测试附件读取四个 WAV，运行 `export INPUT -o SHEET` 和 `apply INPUT SHEET OUTPUT`。AdobeMac、DSPQuattro、Fission、SoundtrackPro 的四份原件在零改动往返后逐字节相等。后两份没有标准 cue。对前两份更改第一个标签，`diff` 列出对应 ID，保存后 Runfold 和 ffprobe 均读到 `Field correction`，PCM SHA-256 保持一致。这支持 BWF MetaEdit 用户请求中的内嵌标记校订场景，外置 CUE 和私有标记仍依赖其他程序。[原始用户讨论及附件](https://github.com/MediaArea/BWFMetaEdit/issues/107)

独立生成 10 帧、48 kHz、24 位立体声 PCM、Windows-1252 CSET 及带 0xab 填充的私有块。给首末帧添加 ID 0 和 4294967295，标签分别为 `€ group` 与空串。保存并重开后均正确，PCM 的 SHA-256 为 `0ddde28e40838ef6f9853e887f597d6adb5f40eb35d5763c52e1e64d8ba3bfff`，私有块字节保持原样。尝试写已有目标、尝试在第 10 帧添加标记均返回 2。项目原有 9 项测试通过。

## W05-1　零循环音高元数据阻断合法移位（中）

在 24 位 PCM 中加入 36 字节的标准 smpl 头，九个小端 uint32 分别为 `0,0,20833,60,0,0,0,0,0`，其中循环数为 0。加一个 ID 7、位置 3 的普通 cue。ffprobe 将输入识别为 `pcm_s24le,48000,2`。导出后把位置改到 4，执行：

```sh
python runfold.py diff pitch-only.wav pitch-only.json
```

退出 2，报 `runfold: moving cues with sampler loops is unsupported`。程序通过块是否存在来判断是否有循环，误拒绝了只声明音高的采样器元数据。关闭条件为零循环 WAV 能移动并重开，原 smpl 字节和 PCM 均保留；已有实际采样循环的保护继续有效。若选择保守边界，文档和报错应明确拒绝任何含 smpl 块的输入移位。

本轮可复验命令为 `python -B /tmp/33f-workflow-probe/check05.py`，独立试件由脚本现场构造，结果在同目录 out05.txt。外部录音仅在本地验收使用。
