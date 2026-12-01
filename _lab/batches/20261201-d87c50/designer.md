# Codex Designer 与浏览器核查

2026-12-01 UTC，读取 `juglanshutao-sudo/codex-designer` 的 `feat/codex-wish-native` 分支。GitHub 返回提交 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`，入口文件的 Git blob 为 `2ea30c9965b3f64e33e11683d5c4ca36e8520ccc`。本次通过仓库读取方法材料，沿用工作环境已有的浏览器与 Playwright，新增依赖为零。[分支快照](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)

| 已读路径 | 对本次作品的具体作用 |
| --- | --- |
| `SKILL.md`、`prompts/wish-mode-full.zh-CN.md`、`README.md` | 先查旧作的机制，比较至少六项候选和三类体验，针对所选题的最大假设先做有限次试验。新界面比较四个结构性不同的方向并自主决定。实际任务给定的目标仓库、路径及权限优先。 |
| `references/design-methodology.md`、`references/craft-patterns.md` | 用可检验的因果句描述主操作与反馈。视觉选择须解释这个机制，具体到首屏操作、文字层级、状态色、焦点、触屏与减少动态效果。 |
| `examples/README.md`、`examples/02-daylight-editorial-serif.md` | 已看编辑式明亮方向如何用留白和字体对照组织主视觉。作品可据其核心操作自行设计。 |
| `references/wish-toolkit.md` | 编排至多一套；生成艺术、视频、科研与其他方法依项目选择。README 应区分实际运行、阅读参考、未验证。 |
| `references/delivery.md` | 分别记录实际功能操作、可查看的截图与盲审、远端持久化核验。 |

OpenAI 的 Playwright 入口也已读取，Git blob 为 `77c01afb31aa602d0b002ae2438c2b67f0335fcb`。其 CLI 工作序列是打开页面、检查可操作元素、输入、再检查变化、截图。环境已有 `npx`，本次 smoke test 直接调用已安装的 Python Playwright 1.62.0 和 `/usr/bin/chromium`，未调用其专用 CLI 包装器。[Playwright 入口](https://github.com/openai/skills/blob/main/skills/.curated/playwright/SKILL.md)

## 现有环境实测

使用系统 Chromium 156.0.8078.79，在 320 × 180 视口打开一页 Canvas 测试内容，绘制一块十六进制颜色为 `#326acc` 的矩形。Playwright 取得 PNG，Pillow 13.0.0 解码得到相同尺寸，并在矩形内部得到 RGB (50, 106, 204)。这是截图链路的验证，作品自身的功能与视觉仍须用实际页面验收。在本工具环境内，默认沙箱阻止浏览器启动时的本地 socket 操作；对本条命令指定受限附加权限 `network.enabled=true` 后，系统浏览器成功启动并完成上述检查。

## 作品的可执行验收方法

1. 从项目文档写明的入口启动，使用仅绑定 `127.0.0.1` 的静态服务，从项目子目录 URL 导航。用安装好的 Python Playwright 调用 `chromium.launch(executable_path="/usr/bin/chromium")`，为两个独立 context 设置桌面视口（例如 1440 × 900）和触屏小屏（例如 390 × 844，`is_mobile=True, has_touch=True`）。
2. 桌面使用真实按键、指针和控件，手机使用点击或触摸事件。实际操作一轮主玩法或创作流程，验证显示与状态变化。若作品有保存或导出，重新载入或解码导出物进行验证。解除焦点、弹窗、误输入恢复以及 reduced-motion 按功能需要检查。
3. 等待字体和可用状态就绪，动态游戏或艺术作品可在真实暂停后的可重现状态截图。保存实际普通首屏和发生操作后的作品状态，保留文件名、视口、入口和操作步骤。动画时刻可使用作品自身的种子、暂停或回放能力复现。单独检查浏览器错误、素材失败和小屏溢出。
4. 把两张实际 PNG 和用户希望达成的体验交给独立的新代理，创建代理时使用 `fork_turns="none"`。要求逐一实际打开图片，只从画面指出位置、所见现象及其对操作的影响。首次评审完成前，评审者只收到目标和截图；实现方随后对照实测布局核对问题。按影响修复，再用相同视口与操作复拍，最多两轮有目的的视觉改进。功能与保存另行实测。
