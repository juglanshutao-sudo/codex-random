# 指定分支的设计与 Wish 方法

查阅日期为 2026-12-01 UTC。通过 GitHub 连接器按 `feat/codex-wish-native` 读取 [Codex Designer](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native)。本次将原文作为方法阅读，未安装该 Skill、未执行其 CLI。各负责人可检查下列文件的 blob SHA。

| 文件 | blob SHA | 所读内容 |
|---|---|---|
| [SKILL.md](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/SKILL.md) | `2ea30c9965b3f64e33e11683d5c4ca36e8520ccc` | 从机制、四个设计方向到功能、视觉和保存三类验收 |
| [Wish 全文](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/prompts/wish-mode-full.zh-CN.md) | `660c6f940f7e3610ed34b1e29a77055e4a696275` | 最大风险、可证伪试验、预算、失败时调整范围、实际验证 |
| [设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/design-methodology.md) | `3aa623982a75aa65e173261e8a7b5490f572781b` | 分别选择因果机制与视觉组织，将第一次操作放在首屏 |
| [视觉与运行检查](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/craft-patterns.md) | `62055d9367629c06199e02840043d66efdd818bf` | 触屏、键盘、对比、层叠和排版检查 |
| [Wish 工具库](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/wish-toolkit.md) | `37e82bf8bdadd4fad4fc1635a077bc0beb89c198` | 可选依赖、环境兼容、参考与运行的准确记录 |
| [验收记录](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/delivery.md) | `e05c94c8ec8b6869f852ba0e6ddf9c14ce06983b` | 完成状态分别绑定运行结果、真实图片和远端读取 |
| [视觉范例目录](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/examples/README.md)和[纸质目录范例](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/examples/05-tactile-paper-directory-and-cards.md) | 范例目录 `009ba43691a1ced3109568f47e22ea2bc84540c3` | 读了范例目录和范例 05。纸地、文字层级及硬尺线可供排印项目参考，作品需自行形成布局 |

## 应用于本批

1. 有界面项目先比较四个在结构或输入隐喻上有实质差异的方向。确定第一个动作、视口顺序、状态信息、焦点、触屏和 reduced-motion。各项目的四个备选方向及选择理由已记入候选 JSON。
2. 登记被共同分支接纳后，由项目所有者运行 V0。先检验决定成果能否成立的假设，写下判据和失败处理。作者应把真实源数据、执行命令、输出和已知边界保存在自己的目录。
3. V1 做完可实际体验的完整流程。V2 接受独立审查、修正和复验。V3 对比参照后解决一项重要差距。每阶段材料指向实际版本和证据。
4. 视觉验证要实际启动目标版本、操作、截桌面和小屏稳定画面。视觉盲审者先只看截图和目标，实际打开图像。记录所见、影响和修正后复验；手势响应、音频、保存、导出另作实测。
5. 本批 v3 说明书第 5.1 节采用 16 个拟立项加至少 6 个不同备选的统一池，第 10.2 节要求重大问题持续处理，覆盖了单项目 Wish 的默认候选计数及最多两轮视觉修正。
6. 术语和证据区分清楚。本次是候选与方法研究。项目负责人尚需运行算法、设计实现、浏览器操作、独立评审、项目保存和远端复核，才能分别声明相应状态。
