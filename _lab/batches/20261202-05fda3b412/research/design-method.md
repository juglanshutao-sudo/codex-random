# 20261202-05fda3b412 设计方法核查

2026-12-02 UTC。GitHub 连接器查得 `juglanshutao-sudo/codex-designer` 的 `feat/codex-wish-native` 指向 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`，下列各项均按该提交读取。入口 `SKILL.md` 的 blob 为 `2ea30c9965b3f64e33e11683d5c4ca36e8520ccc`。实际采用可读原文的方法，未安装仓库或执行其脚本。[提交](https://github.com/juglanshutao-sudo/codex-designer/commit/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)

| 已读路径 | 相关内容 |
| --- | --- |
| `SKILL.md` | 许愿项目的探索、实现、图审、分项验收与交付 |
| `prompts/wish-mode-full.zh-CN.md` | 可验证机制、取舍、试验预算、工具边界 |
| `references/design-methodology.md` | 选题和视觉分别发散、风险试验与收敛 |
| `references/wish-toolkit.md` | 依任务选择必要工具，分别说明阅读与实际调用 |
| `references/craft-patterns.md` | 排版、状态、操作层级、字体、动态和小屏检查 |
| `examples/README.md` | 五种视觉语言示例索引 |
| `references/delivery.md` | 功能、图审、仓库保存三类证据的记录格式 |

**批次应用。** 在仓库已知机制基础上比较至少六项、覆盖三类的候选，记录每项新意、难点、关键假设和有限资源下的验证条件。入选机制能表述为用户输入、真实计算、可观察结果的因果关系。为最大技术或体验风险设试验预算和可判断的成功条件。新界面比较四种结构或操作隐喻，并由创作者说明取舍。桌面和小屏的首个视口均应能理解作品的核心，重点操作应容易发现；焦点、触屏、减少动态等按作品实测。

**独立图审。** 新评审者以空上下文接收用户目标和匿名真实截图，实际打开图片后记录问题位置、可见证据、影响、优先度。实现者随后查运行时布局、操作及源码，核实原因，修正并用同视口和同状态复验。独立图审与功能、保存验证各自留证。依本批说明书 10.2（由总负责人明确），以实际问题修复并复验为准，原 Skill 的两轮建议不作为终止条件。评分仅辅助定位。未独立看图时注明自审或视觉验收未完成。

**环境试验。** Python Playwright 1.62.0 搭配系统 Chromium 156.0.8078.79，指定 `executable_path="/usr/bin/chromium"`。默认沙箱下 Chromium 启动时因本地 socket 权限被拒而退出；使用单条命令 `sandbox_permissions="with_additional_permissions"`、`additional_permissions={"network":{"enabled":true}}` 后，未访问外网即成功启动。以 390×844 视口在内存生成 PNG，Pillow 读取到 186 种像素颜色。测试字串“光明与形状”的五个字形，经 Chromium DevTools 实际报告由 `Noto Sans CJK SC` 渲染。本机另有 `Noto Serif CJK SC`、`Noto Sans Mono CJK SC`。这是浏览器能力探针，项目图审需另取成品截图。
