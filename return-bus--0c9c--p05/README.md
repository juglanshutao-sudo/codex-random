# Return Bus · 远端返送校线台

远端嘉宾听到自己的延迟副本时，只看他那一路推子可能找不到问题。Return Bus 把接线清单展开成一张「谁听到谁」的表，指到把声音带回去的那一根送线。适合直播、广播或播客工程师在彩排前检查接线设计，也能将一次多轨录音分成每位嘉宾应听到的 WAV 文件。

## 三分钟走完一次彩排

在本目录运行以下命令。Python 3.10+，运行主程序只需标准库。输出目录需要是新目录。

```sh
python3 return_bus.py audit examples/wrong-aux.json
python3 return_bus.py audit examples/show.json
python3 examples/linecheck.py /tmp/show-linecheck.wav
python3 return_bus.py render examples/show.json /tmp/show-linecheck.wav /tmp/show-returns
python3 examples/check_audio.py /tmp/show-linecheck.wav /tmp/show-returns
```

第一条命令退出码为 2。伦敦的输入走了 `london → bridge → to-london`；主持从 floor 和 bridge 两次进入伦敦；垫乐 theme 两地均听不到。打开 [正确接线](examples/show.json)，比较 [故障接线](examples/wrong-aux.json)，按编号断开多余的 bridge 送线，将 theme 接回 floor。正确接线的两路返送如下，列顺序同时就是输入 WAV 的交错通道顺序。

| 收听端 | studio 主持 | theme 垫乐 | london 来宾 | accra 来宾 |
| --- | ---: | ---: | ---: | ---: |
| to-london | 1/2 | 1/4 | 0 | 1/2 |
| to-accra  | 1/2 | 1/4 | 1/2 | 0 |

播放生成的两路 WAV。每 0.5 秒切换一次，依次为主持、垫乐、伦敦、阿克拉、静音、全体。第三段在伦敦返送中应静音，第四段在阿克拉返送中应静音。每一端最后一段仍有三轨。逐帧核对脚本检查全部 72,000 个输出采样。

## 换成自己的工程

1. 在 JSON 中填写按 WAV 实际通道次序排列的 `sources`。角色为 `host`、`program`、`remote`。至少一名主持和一名远端。名称用字母开头，可用数字、下划线和连字符。
2. 只要录入源清单，就可用 `python3 return_bus.py plan roster.json > patch.json` 生成基准接线。它对每个远端建立 `to-源名` 输出，其他输入均以单位增益连接。根据监听电平调整每条送线。
3. 在 `buses` 声明 AUX 名称，逐根从源向输出录入 `sends`。每项是 `[起点, 终点, 线性增益]`。十进制、整数和分数字符串都可用，建议小增益使用分数。0 表示静音，负数表示反相。输入与输出、总线要分别命名。
4. `audit` 打印 JSON 证书，`routing_ok` 检查每个非自身源恰经一条有效路径到达、每个自身源没有有效路径。每条问题带有线号、累计系数、路径总数和最多两条实例。增益相消仍会留下物理接线路径。结构或文件错误返回 1，路由违规返回 2，合格返回 0。
5. `render` 接受采样同步的交错 PCM16 WAV。源列表决定轨道名。检查通过后，为各远端保存单声道 WAV 与 certificate.json。输出保留输入采样率，量化采用绝对值四舍五入后还原符号，超量程钳位。`max_sum_abs` 是满刻度输入叠加的理论上界，`clipped_frames` 是本次录音真正超量程的帧数。后者非零时应降低送线增益再渲染。

## 证据与边界

[公开工作流及三个参照](docs/workflow.md) · [阶段记录](docs/stages.md) · [FFmpeg 脉冲对照](evidence/v0.py) · [成功证书](evidence/show-certificate.json) · [故障证书](evidence/fault-certificate.json)

证书描述工程师录入的固定线性路由。它假设每个非自身源均应听到一次。实际设备上请核对端口次序、静音与 AUX 状态。动态推子、延时、声学回授、远端回声消除、硬件控制和立体声声像超出模型。支持最多 32 个单声道源、256 个节点、2048 根送线。活跃回路会被拒绝。示例音频由本项目公式合成，源码与示例均为本批原创；外部文档仅链接引用，FFmpeg 仅用于可选独立基线。

批次 20261202-0c9c263bc407 · P05 · 负责人 /root/p05
