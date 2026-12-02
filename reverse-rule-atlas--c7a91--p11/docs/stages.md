# 阶段记录

| 阶段 | 目标与实际改动 | 执行验证与结果 | 仍待推进 |
|---|---|---|---|
| V0 · 核心验证 | 锁定小环穷举、独立已知规则与隔离进程恢复判据，编写纯函数单步正向与逆向引擎。 | `node tests/reverse.mjs`；[原始 JSON](../evidence/v0.json)列出 174,080 个双向断言、1,700 个已知解检查和五组冷启动恢复的完整两行状态。 | 验证浏览器界面的代号、支线与文件往返。 |
| V1 · 完整流程 | 制作双向印样工作室、逐位规则和种子编辑、探针分支与来源冻结、差异图、双色矢量印版、携带种子的图谱和末对 JSON。 | `node tests/model.mjs`；`python tests/browser.py`。见[模型验证](../evidence/model.txt)与[已执行的浏览器断言](../evidence/browser.json)。[示范图谱](../evidence/example-atlas.json)和[差异图](../evidence/fork-difference.svg)来自浏览器下载。 | 等待独立使用和视觉审查。参照差距包括回程演示的可读性。 |
| V2 · 独立审查修正 | [独立报告](../reviews/review_games.md)复现了来源规则 90 被导出为支线规则 30 的错误。统一来源/支线状态选取，来源采用只读规则与双行检查、明确显示名称和导出对象；差异视图标出编辑与保存的支线。移动播放按钮改为两行成组，增加本地站点图标。 | `node tests/subjects.mjs` 对三视图各检查三代并验证从来源再分支；[结果](../evidence/v2-subjects.json)。`python tests/review_browser.py` 在独立 HTTP 服务上从 7 位环执行原复现，三类真实下载均在新页面重开匹配；320/390 像素同排、资源 HTTP 200；[真实结果](../evidence/v2-browser.json)。 | 用户仍只能目视回卷或自己编写脚本验证两份独立检查点。 |
| V3 · 独立末对重建与可携带比对 | 参照 TimeTun 可亲手反转的实验及 Wolfram 的连续两行输入，从当前末对指定过去/未来任意合法代，重建两行、导入另一份检查点、指出差异格并产生可由 CLI 重放的见证。可将重建结果直接作为新原版。 | 全新的浏览器会话只收到 +84 的末对，导入外部目标之前已恢复 −17 的两行。之后 158 位吻合；改一位时定位到前一行第 0 格。提升为新原版后导出的目标与独立文件相同。[26 项 Chromium 检查](../evidence/final/browser.json)、[CLI 重放与反例](../evidence/final/cli-replay.json)、[最终 HTTP 回归](../evidence/final/v2-browser.json)。 | 尚未在实体手机或其他浏览器实测。见证检查输入一致性，无法鉴定提供者的身份或文件来历。最终版待独立复查。 |
