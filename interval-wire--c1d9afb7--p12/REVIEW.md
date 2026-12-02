# P12 · 独立验收

离线查询增删边历史中的连通性与有效路径见证。 生成绑定历史前缀的证书；独立核验器接受另一条有效路径，也能拒绝失效边、错误断开侧和错误计数。通过 10 万事件、6 万查询的实测。

项目负责人 `/root/p12`。参与独立检查的代理为 `/root`、`/root/review_play`。首次可运行版本为 [852fb484d7](https://github.com/juglanshutao-sudo/codex-random/tree/852fb484d78ffaee445babc8ee9b48fc95526444/interval-wire--c1d9afb7--p12)，本次复验的源码为 [9b62909233](https://github.com/juglanshutao-sudo/codex-random/tree/9b629092335e6e0c7b585279d23ae093ac4cbaa6/interval-wire--c1d9afb7--p12)。

首版检验、反例与修正要求可查 [p12-v1.md](../_lab/batches/20261201-c1d9afb7/reviews/p12-v1.md)。

最终源码的操作、输出与复验结果可查 [experience-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/experience-v3.md) · [root-final-workflows.json](../_lab/batches/20261201-c1d9afb7/reviews/root-final-workflows.json)。

面向给定的离线事件历史，见证只说明查询时刻。 [使用与复现](README.md) · [阶段记录](README.md) · [成品或证据](examples/relay.proof.jsonl) · [批次交付](../_lab/batches/20261201-c1d9afb7/report.md)
