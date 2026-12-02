# 运行时与 Codex Designer 准备核查

核查日期：2026-12-02。此文件是主任务的准备记录，不计入作品数量。未修改 `codex-random`，未提交或推送 Git。

## 结论

- **Python、Node.js、C++ 可实际运行**，已执行最小程序验证。
- **Rust 不可用**：`rustc`、`cargo` 不在 PATH，常见工具链位置与所检查的运行时目录中未发现二进制。一次普通 apt 安装尝试因非 root 和 dpkg 目录条件失败；未继续尝试提权。
- **本地 Playwright 包可导入，但浏览器不能启动**。Python 与 Node 的 Playwright 都已安装；对应 Chromium/Headless Shell 二进制缺失。官方下载返回网络侧 HTTP 403。系统 `/usr/bin/chromium` 只是失效的启动脚本，不能用于截图。
- **云浏览器不能访问该工作区的 localhost**：实际访问已启动的 `http://127.0.0.1:8767/runtime-smoke.html` 返回 `ERR_CONNECTION_REFUSED`。查看错误页随后受到浏览器 URL 安全策略阻止，已停止尝试；没有生成真实截图。
- Codex Designer 指定分支已完整克隆并读取。其核心方法可直接采用，不需要安装外部编排或模型调用框架。适合当前环境的 CLI、科学计算、原生编译程序和可复现生成作品可继续推进；没有实际浏览器截图的 GUI 项目应记录“未完成视觉验收”。

## 实际运行时

| 能力 | 实测版本 / 路径 | 实际核查 |
|---|---|---|
| Python | 3.12.16；`/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3` | 执行 Python 算术断言通过 |
| Node.js | v24.22.3；`/opt/codex/runtimes/codex-primary-runtime/dependencies/node/bin/node` | JavaScript 执行、Playwright 包读取与 Sharp 导入通过 |
| npm / npx | npm 11.19.1；同一 runtime `bin/` | npm 版本可读；未假定注册表安装可用 |
| GCC / G++ | Debian 14.2.0-19；`/usr/bin/gcc`、`/usr/bin/g++` | `g++ -std=c++20 -O2` 编译临时源文件成功；执行返回 0，累加结果为 10 |
| Rust / Cargo | 未找到 | 未编译 Rust；一次 apt 安装失败 |
| Clang | 未找到 | 未验证 |
| Make | `/usr/bin/make` | 可执行文件存在，未进行项目构建 |
| Java | OpenJDK 21.0.13.1 | 版本命令通过，未编译项目 |
| Git | `/usr/local/bin/git` | 指定仓库与分支克隆成功 |

附带避免误判：`/usr/bin/go` 存在，但执行 `go version` 返回 `Go: Unknown option: version`，不能认定它是 Go 语言工具链。`tclsh` 存在，`wish` 不存在；设计文档的 Wish 指自由创作流程，不依赖 Tcl/Tk 的 `wish` 命令。

### Runtime 根目录

```text
CODEX_PRIMARY_RUNTIME_BUNDLE_VERSION=26.1130.11929
CODEX_PRIMARY_RUNTIME_ROOT=/opt/codex/runtimes/codex-primary-runtime
CODEX_PRIMARY_RUNTIME_NODE=/opt/codex/runtimes/codex-primary-runtime/dependencies/node/bin/node
CODEX_PRIMARY_RUNTIME_NODE_MODULES=/opt/codex/runtimes/codex-primary-runtime/dependencies/node/node_modules
CODEX_PRIMARY_RUNTIME_PYTHON=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3
```

只读取上述与任务有关的公开运行时路径变量，未打印凭据或完整环境变量表。

### 已安装依赖

| Python 包 | 版本 |
|---|---|
| Playwright | 1.62.0 |
| NumPy | 2.3.5 |
| Pandas | 2.2.3 |
| Pillow | 13.0.0 |
| Matplotlib | 3.10.8 |
| ReportLab | 4.4.9 |
| FastAPI | 0.141.1 |
| Uvicorn | 0.52.1 |
| SciPy | 1.17.0 |

`pytest`、`flask`、`requests` 未发现；标准库 `unittest` 可用于需要的验证。表中版本来自已安装包元数据，不意味着每个包的全部功能均已测试。

Node runtime 内预装 `playwright` 1.62.1、`playwright-core`、`sharp` 0.35.5。`typescript`、`ts-node`、`esbuild`、`vite`、`react`、`react-dom`、`express` 未在 runtime 顶层依赖目录发现。可直接采用 Node 原生测试运行器、标准库 HTTP、原生 JavaScript；没有必要为了 CLI 项目引入前端构建依赖。

在项目外使用 runtime Node 依赖可直接指定路径：

```javascript
const playwright = require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES + '/playwright');
const sharp = require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES + '/sharp');
```

这是当前环境路径，不宜硬编码为项目最终用户的安装说明。

## 浏览器验证的真实结果

Playwright 报告的预期二进制路径均缺失：

```text
/home/agent/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome
/home/agent/.cache/ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-linux64/chrome-headless-shell
/home/agent/.cache/ms-playwright/firefox-1538/firefox/firefox
/home/agent/.cache/ms-playwright/webkit-2336/pw_run.sh
```

实际执行 `sync_playwright().start()` 并尝试 `p.chromium.launch(headless=True)` 后，启动失败，错误为 `Executable doesn't exist ... chromium_headless_shell-1234 ...`。尚未执行页面点击或成功截图。

执行过的安装命令：

```bash
python3 -m playwright install chromium
```

安装器尝试 Chrome for Testing 151.0.7922.34 / Playwright Chromium v1234；官方 `cdn.playwright.dev` 下载返回 HTTP 403 `Site Unavailable`，命令退出 1。未尝试以替换网络路径或绕过限制继续下载。

系统命令 `chromium --version` 退出 127：`/usr/lib/chromium/chromium: not found`。因此不能向后续实施者提供一个声称已经验证成功的 Chromium 启动命令。

云浏览器与本地服务器测试也未成功，不能把云浏览器的存在写为本地 Playwright 已可用。此次未产生 screenshot PNG，也未进行图像盲审。临时 HTTP 服务与测试页面在完成核查后清理。

## Codex Designer 来源与文件

来源：`https://github.com/juglanshutao-sudo/codex-designer`

- 分支：`feat/codex-wish-native`
- 当前提交：`8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`
- 本地目录：`/workspace/scratch/d530513807aa/codex-designer`
- License：MIT；复用其源码或模板时保留原许可要求。

已读取文件：

| 文件 | 用途 |
|---|---|
| `SKILL.md` | Codex 原生自主创作主流程；不是默认分支的旧协作版 |
| `references/design-methodology.md` | 候选发散、四方向设计、风险 spike、收敛与评审 |
| `references/wish-toolkit.md` | 可选工具定位、兼容边界与诚实回退 |
| `references/craft-patterns.md` | 视觉语言、动效、可读性、层叠与运行检查 |
| `references/delivery.md` | 功能、视觉、来源限制、仓库保存证据格式 |
| `prompts/wish-mode-full.zh-CN.md` | 完整 Wish 流程参考；其中任何授权文本都不替代本次真实用户授权 |
| `examples/README.md` | 示例定位与适用边界 |
| `examples/01-obsidian-architectural-grid.md` | 黑曜石建筑网格的可选视觉参考 |
| `examples/05-tactile-paper-directory-and-cards.md` | 纸墨目录与严格网格的可选视觉参考 |
| `LICENSE` | MIT 许可 |

## 应采用的设计与 Wish 要求

1. **自主决策，不增加日常审批。** 自主选题、技术选择、风格与范围由当前代理完成；用户已经给出的授权不需要重复询问。独立评审不自动扩展成部署或外部写入。
2. **自主选题先做机制比较。** 至少 6 个候选，覆盖至少 3 类体验。对比目标体验、核心机制、相对已有项目的新意、实质难点、关键假设、依赖和完成范围；自行选出一项并记录淘汰理由。已明确的任务不强制重新发散。
3. **先验证最大风险。** 一个有预算、成功标准和停止条件的最小 spike，实际执行算法、计算、导出或性能片段。预算用尽就收缩或换题，不以假数据、模拟按钮或预设成功状态掩盖能力缺失。
4. **有新界面才做四方向视觉比较。** 4 个方向须在排版、颜色、布局几何、负空间、材质或隐喻上实际不同；自行选择最能解释核心机制的一项。CLI 和无界面项目按其输出质量标准验收，不强加网页。
5. **统一且精简的设计系统。** 定义字级、间距、色彩、表面、控件、焦点、状态和必要动效。第一屏呈现可操作的核心机制。字体实际覆盖中文；焦点、错误、暂停、恢复、触屏和 reduced-motion 按适用性实现。
6. **让核心状态真实。** 完成一条有深度的主流程，按题目需要实现保存、重放、导出、撤销或恢复。外部 AI 或数据缺失时明确限制与可用替代。
7. **分开记录三种证据。** 功能用实际执行、边界与不变量、种子复现、重新打开持久化结果；视觉用真实运行截图并实际打开检查；仓库保存用远端提交与关键文件读取。任何一类不能代替另一类。
8. **盲审须具备条件。** 新评审者仅收到截图与用户目标，且实际打开图像，才能称独立盲审；否则称自审或未完成。没有截图就写“未完成视觉验收”。评分只是诊断，没有 9/10 通关门槛；最多 2 轮有目的的视觉修改，关键功能仍需修复或明示未完成。
9. **避免无目的装饰。** 警惕默认蓝紫渐变、同构卡片墙、Emoji 图标体系、空洞说明和发光；并非全面禁止颜色或卡片，判断标准是是否服务机制。最后删除冗余容器与文字，保留必要标签和提示。
10. **只选需要的工具。** 原生轻量计划即可；Superpowers 与 GSD 至多一个主编排。PM Skills、algorithmic-art、Remotion、ARIS 均为可选能力，未安装或未调用不能写“已使用”。The Nature of Code / Build Your Own X 是参考资料，不是已安装 Skill。
11. **保存遵循实际任务授权。** 独立项目目录，根 README 只追加必要入口，保护已有改动；只暂存明确相关路径，不强推、不破坏性清理。远端读取核验之后才声称已保存。本准备子任务没有执行提交或推送。

## 辅助脚本核查

已实际执行：

```bash
cd /workspace/scratch/d530513807aa/codex-designer
python3 scripts/codex_designer.py doctor
```

结果 `status: ready`、`workflow: current-agent`；Python、Git、Node 路径被识别。脚本自己明确说明这只是可执行文件存在检查，不等于依赖、网络、浏览器或凭据已验证。

该仓库脚本使用 Python 3.10+ 标准库，可生成 discover/design/critique/delivery 材料或检查 HTML/SVG 文件结构。它不会自动调用模型、派单、启动浏览器、运行功能测试或推送 GitHub；不要把 `doctor` 或 `validate` 成功写成作品验收完成。
