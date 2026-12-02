# 本批界面设计与可复验取证

已通过 GitHub 连接器读取 `juglanshutao-sudo/codex-designer` 的 `feat/codex-wish-native`。按分支查询提交所得 SHA 为 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`。这是设计方法来源。本记录只证明资料阅读。

| 已读文件 | 应用方式 |
|---|---|
| [README.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/README.md) | 从自由选题推进到可运行、可复核的主流程 |
| [SKILL.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/SKILL.md) | 将机制、视觉方向、执行与验收对应起来 |
| [references/design-methodology.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md) | 新建界面比较四种实际组织方式，记录选取理由与首个可执行操作。先用明确算例或实际导出检验最大风险 |
| [references/craft-patterns.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/craft-patterns.md) | 逐项按需检查字体覆盖、对比度、浮层、焦点、素材实际加载、窄屏、减弱动效和错误状态 |
| [references/delivery.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/delivery.md) | 分开记录功能操作、运行截图、评审观察、修复复验与远端文件核对 |

对实验界面，把基线与候选方法放在相同输入、尺度和随机种子下，读者能调整一项输入并观察指标与结果是否同步变化。对创作工具，把可操作对象放到首屏，用生成、修改、导出、重新读取同一个成果形成真实演示。游戏记录玩家的一次选择及其对下一局面的具体影响，覆盖终局与重新开局。CLI 与无界面项目选用真实命令记录、样例输入和可检查输出，注明运行环境。

每个有界面的项目记录网址或命令、视口像素、数据与 seed、实际交互序列与画面状态。在动画稳定后保留桌面和适用的窄屏截图，并实际打开查看。视觉盲审先只提供图片与用户目标，再独立验证键盘、持久化、计算或导出。对发现的问题保留位置、观察、影响、修正与同条件复验，区分尚未运行的场景及截图看不到的功能。
