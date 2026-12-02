# 原生 Codex Designer 与验证环境

2026-12-01 通过 GitHub connector 读取 `juglanshutao-sudo/codex-designer` 的分支 `feat/codex-wish-native`。分支提交 [8485e3bc873d5c6395afc0cfbcbae52560ca8ce3](https://github.com/juglanshutao-sudo/codex-designer/commit/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)。未将技能安装到用户账号或运行其可选 CLI。

## 可执行流程

1. 先盘点目标仓库已有机制。至少提出六个候选，覆盖三类体验。每项记录受众、机制与新意、差异、两个难处、最大假设、依赖及最小范围。比较兴趣、深度、可行性、资源风险、验证成本，自主选定。
2. 最大风险先做实验。事前给出成功标准、尝试预算和退出条件，然后运行能证实或推翻判断的小算例、渲染或导出。保留结果。
3. 新界面要考虑四种结构上有区别的方向。比较字体、配色、几何、留白、材质、交互隐喻，选择直接解释机制的一种。首屏给出实际可操作的对象。约定支持中文的字体、层级、间距、控件、焦点与动效。
4. 只围绕一条主流程实现足够深的真实行为，按需要提供保存、重放和导出。记录素材和数据来源、实际依赖和许可。在文档区分执行的工具和借鉴的方法。
5. 分别验证功能、视觉与保存。按风险跑真实算法和主流程，测边界、种子、重新打开、导出内容。用浏览器等动画稳定后抓桌面和小屏图。盲审代理仅收目标与截图，并需实际打开图片。按位置、证据、影响、修正、复验记录，最多两轮视觉优化。功能故障独立处理。
6. 只保存获授权的路径。检查暂存文件，保留原目录和根索引，推后回读远端提交、关键文件及根入口。交付运行说明、测试证据、截图和限制。

文档中的可选资源按机制选用，工具记录要反映实际调用。原生轻量计划或 Superpowers / GSD 中的一套可以编排，最多一套。纸墨、编辑式等模板是视觉方法示例。参考的日光编辑式示例以轻背景、衬线标题和一个触感焦点组织视线，可提取其留白和层级方法。

## 读取的原始文件

| 路径 | Git blob |
| --- | --- |
| [SKILL.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/SKILL.md) | `2ea30c9965b3f64e33e11683d5c4ca36e8520ccc` |
| [references/wish-toolkit.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/wish-toolkit.md) | `37e82bf8bdadd4fad4fc1635a077bc0beb89c198` |
| [references/design-methodology.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md) | `3aa623982a75aa65e173261e8a7b5490f572781b` |
| [references/craft-patterns.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/craft-patterns.md) | `62055d9367629c06199e02840043d66efdd818bf` |
| [examples/README.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/examples/README.md) | `009ba43691a1ced3109568f47e22ea2bc84540c3` |
| [prompts/wish-mode-full.zh-CN.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/prompts/wish-mode-full.zh-CN.md) | `660c6f940f7e3610ed34b1e29a77055e4a696275` |
| [references/delivery.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/delivery.md) | `e05c94c8ec8b6869f852ba0e6ddf9c14ce06983b` |
| [examples/02-daylight-editorial-serif.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/examples/02-daylight-editorial-serif.md) | `348fc7039d84a618d1f0cbf1c87c700758ebb1e9` |

亦核对 [OpenAI Playwright CLI 技能](https://github.com/openai/skills/blob/main/skills/.curated/playwright/SKILL.md) 的 GitHub 原文，blob `77c01afb31aa602d0b002ae2438c2b67f0335fcb`。其方法是打开真实页面、检查状态、操作后复查并截图。此环境已验证的是 Python 版 Playwright API，不是该技能包装的 CLI。

## 环境实测

- Playwright Python 1.62.0 与系统 Chromium 156.0.8078.79 可用。默认 shell 沙箱阻止 Crashpad 的套接字，启动报 `setsockopt: Operation not permitted`。对运行浏览器的单次命令使用 `with_additional_permissions` 和 `network.enabled=true` 后，`p.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=['--no-sandbox','--disable-dev-shm-usage'])` 成功，无账号或外部页面。
- 真实 Canvas 读回填充像素 RGBA `[192,112,32,255]`，真实浏览器 OfflineAudioContext 输出单声道 48 kHz 共 4,800 帧，峰值 1。该测试验证工具链，项目仍需单独跑主流程。
- 本机有 ffmpeg/ffprobe 7.1.5、NumPy、SciPy、Pillow。FFmpeg 可编码 Opus、MP3 及 16-bit PCM。系统有 libfluidsynth.so.3 和 /usr/share/sounds/sf2/TimGM6mb.sf2，未做 SoundFont 音色质量检查。系统有 Noto CJK SC 字体。

