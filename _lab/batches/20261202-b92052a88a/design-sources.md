# Codex Designer 设计参考摘记

读取了 `juglanshutao-sudo/codex-designer` 分支 `feat/codex-wish-native` 的提交 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`。以下行号以该提交为准。[固定版本](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)

- 将核心机制写成一个可观察的因果句。界面首屏放首次操作、可调输入和对应结果。已有明确题目或视觉方向时，可以直接沿用该方向。`references/design-methodology.md` 第 9–16、26–32 行，`SKILL.md` 第 36–46 行。
- 用信息用途选视觉语言。例如参数实验可沿用仪器刻度、局部高亮和可读状态，档案可采用纸墨目录和索引。把定制图形集中在一个有含义的焦点，借字号、留白、层级辨认次要信息。`references/craft-patterns.md` 第 7–18 行，`scripts/design_prompts.py` 第 15–27 行。后者是 CLI 实际导入并写入设计/评审指令包的规则，见 `scripts/codex_wish.py` 第 33、310–315 行。
- 对单页说明图或展示图，先留出完整标签区域，再布置主图。日光编辑式示例把视觉对象放在下半幅，让上方有连贯的标题空间；纸墨目录示例给数字、短标签与动作分层，并要求核对图纹横穿文字处的对比度。其素材、卡片与具体配色只适用于相应示例。`examples/02-daylight-editorial-serif.md` 第 14–21 行，`examples/05-tactile-paper-directory-and-cards.md` 第 7–20 行。
- 中文界面实际观察中文和较长标签、字体回退、键盘焦点及小屏溢出。动效说明状态变化；静态展示需要在停止动画后仍传达同一信息。`references/design-methodology.md` 第 28–32 行，`references/craft-patterns.md` 第 20–34 行。
- 展示图打开实际文件检查层次、裁切、可读性。交互操作另以实际输入、状态变化与输出验证，记录视口、操作和结果。代表代码 `scripts/design_assets.py` 第 224–262 行检查独立 HTML 的结构和占位文案，第 265–296 行解析 SVG 并核对根元素。其验证边界列于 `docs/verification.md` 第 29–35 行。`SKILL.md` 第 50–59 行给出视觉和交互证据的验收方式。

本次仅读取该版本的文档与实现。以上是可供当前成果选用的设计与验收依据。
