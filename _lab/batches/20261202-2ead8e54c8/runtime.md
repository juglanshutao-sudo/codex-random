# 本批浏览器与工具实测

批次 `20261202-2ead8e54c8`。2026-12-02 UTC。运行位置为批次共享云机。以下截图来自临时计数器，供复现运行环境；实际作品另行取证。

## 可用环境

| 类型 | 本机实况 |
|---|---|
| 运行时 | Python 3.12.14、Node 24.22.3、npm、GCC、Go、Make |
| 浏览器 | 系统 Chromium 156.0.8078.79，路径 `/usr/bin/chromium`；Python Playwright 1.62.0，Node Playwright、playwright-core、sharp 可解析 |
| 计算与绘图 | NumPy 2.3.5、SciPy 1.17.0、matplotlib 3.10.8、pandas 2.2.3、Pillow 13.0.0、scikit-learn 1.8.0、ReportLab 4.4.9 |
| 其他可执行程序 | ffmpeg、ImageMagick、Tesseract、Godot、Blender、GIMP、Pandoc、pdftoppm 已定位；本轮未对这些程序进行项目级验收 |
| 字形 | 系统有 Noto Sans CJK 与 Noto Serif CJK；计数器使用 `Noto Sans CJK SC`，两张截图中文字均已打开查看 |
| 资源快照 | `nproc` 为 5，`df -h /workspace` 报告约 30G 可用。GPU、物理设备、外部模型服务均未探测 |

## 可复用的测试方法

1. 在项目外的临时测试脚本中加载 Python Playwright；用 `ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(site_root)))` 单独服务项目目录。记录系统分配的端口。使用项目本身的服务器时直接采用其真实入口。
2. 运行测试的单次命令启用 `sandbox_permissions="with_additional_permissions"` 与 `additional_permissions.network.enabled=true`。普通沙箱的套接字被禁用，实测会阻止 Chromium 的 crashpad 和 HTTP 监听。`file://` 导航也遭 Chromium 管理策略拒绝。该方法只访问回环 HTTP，不需要依赖下载或外围服务。
3. 使用 `p.chromium.launch(executable_path='/usr/bin/chromium', args=['--disable-dev-shm-usage'])`。分别以桌面 1280×800、手机 390×844 创建 context；后者启用 `is_mobile`、`has_touch` 与 `reduced_motion='reduce'`。屏幕尺寸可按项目调整。
4. 验证页面语义控件的真实初值、操作与反馈，桌面用 Tab/Enter，手机用 tap。捕获 pageerror 并记录意外的资源加载失败。持久化功能应验证刷新、重开及适用的数据兼容。项目含导出时真正导出，打开或解析文件。等字体和作品加载状态稳定再截图；记录截取时状态、实际宽度、缩放或溢出。每个应用按照自身风险补检查。
5. 将项目自己的截图、运行命令、测试结果和源代码版本一同记录。交给只持有截图与体验目标的新评审者打开图片，回报具体位置和影响。另对算法、持久化、交互与远端保存分别验证。

本机真实运行的夹具、输入及两张原始截图位于 `/tmp/2ead-runtime.eEUagU/`，可执行命令为 `python /tmp/2ead-runtime.eEUagU/smoke.py`。临时目录仅供本工作区使用。桌面 Tab 聚焦与 Enter 激活、手机 tap、两端刷新后计数 1、无横向溢出、手机减少动态偏好、页面异常为空、PNG 尺寸均通过。两张图都已打开，显示中文标题、添加按钮与计数 1。浏览器曾对夹具的可选 favicon 发出一次 404。实验属于环境自检。

## 应用于作品的设计要求

参考了当前 Wish 分支的 SKILL.md、references/design-methodology.md、references/wish-toolkit.md、references/craft-patterns.md、prompts/wish-mode-full.zh-CN.md 与 examples 内纸面工具示例，也对照了本批 V4 说明书第 9、10 节和附录 A。只使用方法和本机 Playwright，未安装整个外部工具库。

- 每个新界面比较四种结构真正不同的形式，使变化落在信息层级、空间、材质、交互映射与布局几何。保留选中理由。第一屏应能触达核心操作，主题跟随机制。
- 每个项目建立自己的字体及中文回退、间距、文字与背景对比、焦点、状态和动效约定。示例中的纸面排版只作方法参考。动效表达状态变化，需要时支持暂停与减少动态。控件在窄屏仍可操作。
- 桌面和小屏确认布局、交互反馈、图层遮挡、裁切及字体。视觉评审应实际打开截图，然后再向作者核实意图。过程记录问题位置、证据、影响、修正与复验结果。V4 要求有实质问题就继续，轮次数和主观分数均不能单独构成通过依据。
- CLI、研究等类型采用终端真实输入输出、原始结果、运行数据与复现实验等对应证据。游戏等动态作品须实测玩法与存档；静态图不承担这些结论。
