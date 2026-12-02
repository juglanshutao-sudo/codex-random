# 批次 20261202-cee797083aff · Codex Designer 参考核验

2026-12-02 实际读取 juglanshutao-sudo/codex-designer 的 feat/codex-wish-native 分支，提交 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`。文件保存在 /tmp/ember-designer-ref。实际运行 scripts/codex_designer.py doctor，报告 Python 3.12.14、git 与 node 可用。未安装第三方 Wish 工具。 [固定版 SKILL.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/SKILL.md)

- 艺术作品先用一个因果句写清输入、变化和反馈。生成作品的参数应真实影响构图、声音或节奏。种子与参数能复现时，可比较同一输入两次输出，再用不同输入检查差异。视频是成果时实际编码并回读。 [Wish 工具参考](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/wish-toolkit.md)
- 新界面的四个方向从构图、字形、留白、材质或交互方式展开，选出最能解释机制的一项，简记理由。首屏展示作品或第一次可操作变化。纸墨目录的秩序和动势杂志的非对称构图可分别服务归档与运动，具体引用只记采用的内容。 [方法](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md) · [案例索引](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/examples/README.md)
- 展示图用实际运行或导出的素材。桌面与适用的小屏分别检查长中文断行、拦截手势的图层、动态亮暗帧的对比，以及键盘焦点。动画进入稳定状态后再截图，减少动态效果时仍须读出关键关系。 [工艺参考](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/craft-patterns.md)
- 保存功能、图像和远端提交各取实际证据。视觉盲审将截图和体验目标交给新评审者，实际打开图像，之后才与实现细节对照。本批按说明书第 10.2 节持续修正重要视觉缺陷并独立复验。 [交付记录](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/delivery.md) · [Wish 完整原文](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/prompts/wish-mode-full.zh-CN.md)

### 本机实测

- Python Playwright 用 executable_path='/usr/bin/chromium' 成功启动 Chromium 156.0.8078.79，以 640×360 视口绘制含中文的 HTML 并截图，Pillow 读回尺寸 640×360。通过 exec_command 的 with_additional_permissions、network.enabled=true 运行此本地测试；缺少该权限时本环境 Chromium 在 crashpad 的 socket setsockopt 处中止。
- FFmpeg 将 1 秒、160×90、12fps 的测试画面和 48kHz 正弦音合成为 MP4，ffprobe 读回 H.264、AAC、48000Hz、1.000000s。编码器列表另有 libvpx-vp9、libopus 和 pcm_s16le。测试片位于 /tmp/ember-toolprobe.mp4，仅用于环境核验。
- 可导入 Pillow、NumPy、SciPy、Matplotlib、ReportLab、Playwright。找到 ffmpeg、ffprobe、magick、Inkscape、Blender、pdftoppm。fc-list 列有 Noto Sans CJK SC、Noto Serif CJK SC、Liberation Sans 与 DejaVu Sans Mono。fc-match 将 Noto Serif CJK SC 解析至 /usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc；Pillow 直接读中日韩合集时需选择合适字体索引。用 XDG_CACHE_HOME=/tmp/ember-fc-cache 可避免 fontconfig 的缓存警告。
