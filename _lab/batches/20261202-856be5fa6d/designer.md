# 本批有界面项目的 Wish 设计与验收方法

2026-12-02 通过 GitHub 读取 `juglanshutao-sudo/codex-designer` 的 `feat/codex-wish-native` 分支，并用同一提交重新读取下列原文。提交为 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`，入口 `SKILL.md` 的 Git blob 为 `2ea30c9965b3f64e33e11683d5c4ca36e8520ccc`。[版本](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)

## 交给项目负责人

1. 自主找题时先核对目标仓库的 README、相近项目机制与实现。Wish 建议至少六个候选、覆盖至少三类，记录操作与反馈、两处实质难点、假设、资源、范围与取舍。对已由批次选定的机制，直接沿用发现材料并说明本项目相对近邻的区别。先规定一次最大风险小试的预算、成功标准与停止条件，运行并记录实测结果。
2. 每个新界面列四个可辨识的方案，各用一行交代首屏里被操作的对象、排版与几何、负空间、材质/色彩和交互隐喻。选择最能表达核心因果关系的一项，写清首次输入及可见反馈。使用已有的相应设计时按需缩减探索。文档中保留取舍即可。
3. 把选中的方案落成可执行约定。写清字号/字体回退、主要颜色与状态色分工、间距、控件尺寸、焦点、动效用途和静态等价表现。中文 UI 核对真实字形。首屏要能直接操作，复杂绘图与动画集中到机制焦点。适用时支持触摸、键盘、暂停、降低动效以及空、错、加载、成功与禁用状态。
4. 从真实输入走到计算/状态变化、反馈、下一步操作。按核心风险选择已知算例、边界、不变量、种子复现或关闭重开等验证。若依赖外部能力，向用户准确呈现配置和降级状态。README 写明运行命令、依赖/素材来源和许可、实际运行的检查、结果和剩余限制。
5. 从实际运行页面捕获入场动画稳定后的桌面及适用小屏图，记录视口、操作后状态、实际路径。打开原图检查裁切、遮挡、内容/控件对比度、素材和字体。对键盘、触摸、减少动态效果、保存和恢复分别做适用的实际操作验证。
6. 独立视觉盲审只向能读图的新评审者提供截图与用户目标；先收观察，之后由实现者结合实际布局、样式和设计意图复核。记下问题位置、图像证据、影响、修正和复验。没有独立评审时标为自审，缺实际截图时写“未完成视觉验收”。设计分支原有两轮建议；实验室 4.1 第 10.2 节明确覆盖此上限，重要问题持续修正并复验。最终报告分别保留功能、视觉、保存证据；仓库写入由本批授权角色负责。

## 固定版本的参考入口

- 技能主流程。[SKILL.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/SKILL.md)
- 自由创作的完整发现、实验和交付要求。[prompts/wish-mode-full.zh-CN.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/prompts/wish-mode-full.zh-CN.md)
- 如何比较四个设计、收敛为一套可操作约定。[references/design-methodology.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md)
- 布局、图层、动效与实际浏览器检查。视觉语言范例可根据机制参照其中一项。[references/craft-patterns.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/craft-patterns.md) · [examples/README.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/examples/README.md)
- 实际调用、仅参考、缺失能力的记录方法及可选工具按需使用的边界。[references/wish-toolkit.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/wish-toolkit.md)
- 功能、视觉、保存的证据格式。[references/delivery.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/delivery.md)
本批按实验室 4.1 第 10.2 节覆盖两轮上限，只要重要问题尚未解决，继续修正并复验。
