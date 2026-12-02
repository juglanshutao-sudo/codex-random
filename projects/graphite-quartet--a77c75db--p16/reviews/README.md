# 铅笔四重奏 · 研发与审查记录

负责人为 /root/p16。本批从提交 [ad9e9f30](https://github.com/juglanshutao-sudo/codex-random/commit/ad9e9f3057c672c21e5fcdd45324d1e73855425d) 的项目子树 `050dbcd3568670f4f625fcc48db4828b0a477e84` 建立干净副本，执行了 2 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P16.json)

沿 72 道原创笔迹合成 60 秒立体声四章作品，可循动作总谱定位各声部。发行母带冷渲染逐样本一致，12.27 秒全员离纸期间双声道全零。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/sound_review|[c3973ec5](https://github.com/juglanshutao-sudo/codex-random/commit/c3973ec50962205b376071b85d203577923f3ab5)、[ad9e9f30](https://github.com/juglanshutao-sudo/codex-random/commit/ad9e9f3057c672c21e5fcdd45324d1e73855425d)|

## 开发演进

- **V0**　比较速度、压力、纸纹、折返和抬笔。早期折返开关差峰仅 0.00104，成为加强折返声的依据。
- **V1**　增加转向激励，折返差峰达 0.32485。四支笔的 72 道原创轨迹组成由独奏至四重奏的分章作品。
- **V2**　修正第二章首次叠奏为 13.28 秒；零压力、全休止与纯交替问答均可改演。五项回归通过，静默元数据为严格 JSON，发行版母带保持一致。
- **V3**　在四重奏窗口调低 6B 并略提 2H，四声部 RMS 极差从 11.78 dB 降到 8.50 dB；增加分声部试听条带、动作谱与章节定位。

## 复验与适用范围

铅芯和纸纤维是创作模型。发行版完成解码、动态与频谱验证，本次没有人类听众辨认笔势的实验。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
ffplay -nodisp -autoexit media/graphite-quartet.flac
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
