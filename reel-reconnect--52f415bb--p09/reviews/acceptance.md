# P09 时间线重连独立验收

评审代理 `/root/review_repro`。版本 `6469de2ef71c7f300fdb3d477380d0794deffcd9`。Git 对比确认工作区受测源码与冻结版本一致；原始 OTIO 及 MOV 采用该版本的 night-shift。运行环境为 Linux x86-64、Python 3.12.14、OpenTimelineIO 0.18.1、FFmpeg 7.1.5。

## 实际交接

项目目录中设 `export PYTHONPATH=/tmp/p09-ref/libs`，执行 `python -B verify.py`，7 个测试通过。另执行 `python -B reviews/acceptance_oracle.py /tmp/reel-independent`，输出路径需预先不存在。脚本实际调用 plan/apply，把另一张可用缓冲卡 CARD-B 及带字面百分号的 Slate 纳入交接，从新目录用官方库重开。三组状态为 ambiguous、one-compatible、missing。新时间线有五个剪辑，三处成功更新，所有显示名与源范围保留。两处选择 B 卡的镜头皆解析到 B 卡的物理文件。在源视频第 1.9 秒解码 1×1 RGB 缩略图，选中蓝卡 (0,0,255)，对照红卡 (254,0,0)。选不完整的 SHORT 被拒绝，无交接目录残留。[独立运行输出](acceptance_raw.txt)

## 待复验问题

中等，负责人 P09。为同一匹配素材 `ROLL#3.mov` 各自写出一条 OTIO 可复读的时间线。在原生绝对 POSIX 路径 `/old mount/ROLL#3.mov` 下，扫描得到零组，消息为 `nonlocal or empty URL`。改为等价的 `file:///old%20mount/ROLL%233.mov` 则正常发现唯一可选项。用户文档声明支持原生 POSIX 路径；直接调用 URI 解析会把此合法文件名的井号误判为片段分隔符。建议区分原生绝对路径与 file URI 的语义，保留原生绝对文件名的井号、问号、字面百分号，并复测真正的远程 URL 和转义 file URI。正常样曲通过，此输入问题待修。

## V3 原始路径与交接接收方复验

提交 `87bb5a6a64a805c49857647bbcb0a54de7e4c783` 已核对。复跑 `python -B reviews/acceptance_oracle.py /tmp/reel-v3-review`，原生绝对路径和等价的 file URI 现在都发现 ROLL#3.mov，状态 one-compatible。蓝卡交接仍成功，仍拒绝不完整候选。8 项随附测试通过。上轮路径问题已关闭。

随后执行 `python -B reviews/acceptance_receiver.py /tmp/reel-v3-review`。脚本在这个独立副本中移走原计划和离线工程，再用 CLI 核查已收到的目录。基准回执为 5 个剪辑、2 个已核对媒体、1 个保留离线组。先改变被选蓝卡字节，再单独改写回执中的剪辑位置，最后单独改变时间线文件；三个独立异常都返回 1，分别指明摘要、引用位置、时间线不符。逐一还原后复验返回 0。实际接收方检查及原交接流程通过。
