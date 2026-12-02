# 阶段记录

| 阶段 | 目标与实际改动 | 执行验证与结果 | 仍待推进 |
|---|---|---|---|
| V0 · 核心验证 | 锁定小环穷举、独立已知规则与隔离进程恢复判据，编写纯函数单步正向与逆向引擎。 | `node tests/reverse.mjs`；[原始 JSON](../evidence/v0.json)列出 174,080 个双向断言、1,700 个已知解检查和五组冷启动恢复的完整两行状态。 | 验证浏览器界面的代号、支线与文件往返。 |
| V1 · 完整流程 | 制作双向印样工作室、逐位规则和种子编辑、探针分支与来源冻结、差异图、双色矢量印版、携带种子的图谱和末对 JSON。 | `node tests/model.mjs`；`python tests/browser.py`。见[模型验证](../evidence/model.txt)与[已执行的浏览器断言](../evidence/browser.json)。[示范图谱](../evidence/example-atlas.json)和[差异图](../evidence/fork-difference.svg)来自浏览器下载。 | 等待独立使用和视觉审查。参照差距包括回程演示的可读性。 |
