# 批次交付入口独立抽验

2026-12-03 UTC。执行者 /root/release_audit。在批次工作目录的单项临时副本上运行。P09、P14 在审计启动时仍处于修订期，本记录不能代替它们最终版本的专项独立复验。

## 用户拿到目录后能否开始

14 项的 project.json.run 从不同的新临时目录真实运行，14 项退出码都为 0。包括 P10 在 Debian 系统 Python、FFmpeg 环境重新生成正片，P12 从谱重渲染音频后做 PCM 审计。P09、P11 各用与运行说明相同的 Python SimpleHTTPRequestHandler 在独立端口实际提供页面，两个入口及两组 CSS、JS 直接请求均为 200。这里未重做各项目评审者的浏览器全流程。逐项命令及结果在同目录 audit-entries.json，发布版可用 [smoke_entries.py](../smoke_entries.py) 在临时目录重跑，以下为抽验当时的记录。

## 出处、演示和相对链接

16 个项目均有自身 README、许可文件和可读取的实际演示文件。四个在登记时列入需求配额的项目为邮件、MOC、笔记本、MARC；项目文档能追到具体问题或使用工作流。手鞠另有纸尺、配线和教学场景的需求依据。候选登记中 16 项各列三个不重复参照。项目内均有三个及以上出处和对照说明，例如 P01 evidence/references.md、P02 stages/references.md、P11 README 和 P14 evidence/sources.md。这次没有重新向外部逐站发起查阅。

在 146 份项目及批次 Markdown 上用 Pandoc GFM AST 识别实际超链接与图片，核对 574 次相对目标，缺失文件或目录数为 0。该计数只含当时已存在的 Markdown，不验浏览器或 GitHub 的自动标题锚点。P07 演示中的可选图片标题和反引号中的 attachment 样例均被正确区分。入口 README 不依赖 /workspace 或批次 /tmp 目录。P10 已给出 Debian 系统软件包列表供重建；观片直接使用提供的 MP4。

## 交付前的两项复核

- P06 工作目录存在 Python 自动生成的 __pycache__ 和三个 .pyc。此次不操作 Git，请主写者核实它们未进入最终树。扫描时最大的作品文件为 P12 主曲 WAV，2,048,044 字节。
- 初查时 P01 的 project.json.review 还指向 reviews 目录，P09、P14 仍在修订。最终整合前，应由批次现有的 verify_delivery.py --catalog 对全部 16 项的项目 ID、快照后的审查入口和演示再做一遍检查。发布时以绑定已冻结提交的独立复验为准。

本次未修改仓库文件，也未作远端核对；远端回执由批次主写者在推送后核验。
