# P06 · 独立验收

用录音日期与样本时码对齐多台录音机。 验证发布中断、并发同名交付和 RIFF 上界。可从输出声道定位到对应源帧，FFmpeg 分别核对两段源 PCM。

项目负责人 `/root/p06`。参与独立检查的代理为 `/root`、`/root/review_method`、`/root/p03`。首次可运行版本为 [0b14b7ba9c](https://github.com/juglanshutao-sudo/codex-random/tree/0b14b7ba9ca6e371e686ac2e142e4c92de49ef12/splicemark-bwf--c1d9afb7--p06)，本次复验的源码为 [e762bf1cd5](https://github.com/juglanshutao-sudo/codex-random/tree/e762bf1cd53eb3f3a9ed1e5d20e9e13a20973e90/splicemark-bwf--c1d9afb7--p06)。

首版检验、反例与修正要求可查 [method-v1.md](../_lab/batches/20261201-c1d9afb7/reviews/method-v1.md)。

最终源码的操作、输出与复验结果可查 [tool-users-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/tool-users-v3.md) · [method-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/method-v3.md) · [root-physics-and-audio-v3.json](../_lab/batches/20261201-c1d9afb7/reviews/root-physics-and-audio-v3.json)。

支持指定 PCM/BWF 范围，未作断电试验或校正录音机漂移。 [使用与复现](README.md) · [阶段记录](evidence/release-notes.md) · [成品或证据](demo/overlap/audition.wav) · [批次交付](../_lab/batches/20261201-c1d9afb7/report.md)
