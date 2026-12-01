# 2791 批次成品可移植性抽查

审查者 /root/p02。对本批 16 个项目实际检查 README、仓内 project.json/批次报告入口、源码中的绝对路径和第三方导入、资源与许可清单。解析各项目共 88 份 Markdown 加批次报告，检查 369 个相对链接实例（数字为归档过程中的一次快照）。另逐一将 /tmp/lab2791/reviews 中尚待归档的报告链接映射到最终项目路径。历史日志中的环境绝对路径不作缺陷。此任务属于批次包装检查，未重跑每项已冻结的独立质量验收。P02 是审查者原负责项目，这次只按全批统一规则检查其包装。

## 发布前须处理

1. **P10/P16 评审附件不能只归档 Markdown。** 已在当前树查到四个坏链接。P10/reviews/review-p02.md 第 3 行指向 P10-blind-p02.md，实际归档名 blind-p02.md。P16/reviews/review-p13.md 第 3、20 行缺 P16-blind-p13.md、P16-review-p13-reproduce.py、P16-review-p13-output.txt。新到 P10-final-p16.md 另引用 P10-final-p16-settlements.png、P10-final-p16-oracle.py，新到 P16-final-p13.md 引用 P16-final-replay-p13.txt、P16-final-rebuild-p13.txt。八个被引文件都确实存在于 /tmp/lab2791/reviews，可统一按原名归档，或以重写相对链接配合命名约定。
2. **体验命令与核验命令分开。** 16 条现有 demo 均指向存在的文件。P05、P11、P14、P15、P16 的 project.json.run 是验证器/复现器；作为实际体验入口时，P05 改用 `python3 stopstrip.py sheet examples/thirds.json`；P11 采用 README 的 emulsion.py 命令输出新作品；P14 采用 geneva.py --out 新目录；P15 可用 `python3 stems.py separate evidence/v1/bench/dictionary.npz examples/round/mix.wav my-stems`；P16 用 `python proof.py build demo/shoal.json my-proof`。P09 的 evidence/desktop.png 是 V1，应采用 README 的 evidence/v3/desktop.png 并将 HTTP 游戏目录启动方式留给玩家。根 README 入口还未出现该批，仅有 _lab/batches/20261201-2791e7e3/report.md 中间表，正式保存时应从根入口可达，状态以复验完成情况刷新。
3. **P08 样本许可须落到实际文件。** P08 examples/SOURCES.md 标注两个完整 FamilySearch 样本未附具体许可，目录唯一上游 Unlicense 明确对应另外两个样本。固定版本链接与哈希可验证来源，但没有说明准许随项目分发这两个样本的条款。已反馈由原作者查对授权；若不具备可核对条款，可将官方样本做可选按哈希获取，用原创同机制材料支撑离线主路径。P06 的外部实谱已正确处理为临时、按原站获取的可选核验，P07 实际随附 BSD 文本。
4. **P10 内嵌字体已补齐。** 实测 fieldbook.pdf、evidence/returned.pdf、evidence/v2/stranded.pdf 嵌入 Droid Sans Fallback Regular 子集；锁定 PyMuPDF 1.26.6 的 MuPDF 为 1.26.11。生成器读取原字体字节数 3,556,308，git blob cc7d41d3483cafbbbda246ee4a2bb93f88a51835 与官方同标签资源完全匹配。经批次负责人授权，仅改 P10/README.md 和新增 third-party/DroidSansFallback-NOTICE.txt；后者为上游版权通知及 Apache 2.0 全文，10,695 字节、blob c5b1efa7aac764ae6d8da63476a2d5cec02a6a5d，已逐字节核验。纸册和程序均未修改。单独分享 PDF 时可同时发送该 notice。[上游通知](https://github.com/ArtifexSoftware/mupdf/blob/1.26.11/resources/fonts/droid/NOTICE)

## 通过项与边界

未在 16 个项目的 .py/.mjs/.sh/.html 等运行、核验或生成脚本找到依赖作者 /workspace、/home 或任务专属 /tmp 的硬编码路径。P09 测试动态绑定回环端口，运行游戏的 HTTP 启动前提已写明。逐项比对 Python 第三方导入与 README/requirements，未发现阻塞产品运行的漏项。P04 的科学库为可选复核、绘图依赖，P09 浏览器回归需要 Node、Playwright 和 Chromium，均已说明。部分核验脚本需要 POSIX 工具（如 P08 sha256sum、cmp），跨 Windows 原生执行需相应环境。未独立联网安装全部锁定版本；不据此声称跨平台运行全部实测。

各项目 README 当前自身的相对链接全部可解析。目录名大小写核对通过。待上述集中归档完成后，应再次在最终树检查项目 README、全部 reviews 与批次展示报告。

## 发布核对

最终项目树已归档上述附件，并修复盲审链接。五个入口现可直接生成或查看作品。字体许可已随包提供，P08 使用原创离线样本；上游公开样本改为按固定哈希可选复现。
