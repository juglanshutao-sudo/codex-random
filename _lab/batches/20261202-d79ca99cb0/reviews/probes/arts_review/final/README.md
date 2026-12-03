# 独立评审重放 · arts_review

在下列命令中以项目并列存放的仓库根目录作为第一个参数，第二个参数为新输出目录。脚本通过仓库的正常入口调用游戏与音轨工具。仓库内须有 bedding-plane、crossing-hands、fence-echo 三个带批次编号的目录。运行环境使用 Linux、Python 3、Playwright、Chromium、NumPy、Matplotlib、Poppler、FFmpeg 与 ffplay；Chromium 的路径可由 CHROMIUM 指定。浏览器测试只在 127.0.0.1 启动临时静态服务。

```sh
python play_games.py /path/to/repository /path/to/new-game-output
python check_score.py /path/to/repository /path/to/new-score-output --whole-edition
```

play_games.py 使用触控与桌面浏览器，采集 P09 两个岩盘与独立公开枚举、P10 双交接及同刻端点事件、分支恢复与写回的结果。脚本把两张新截图写入指定目录，具体观测打印到标准输出。两张 V3 原始实测图和文本在 v3-evidence；分别是新岩盘探明后的切线研究与 D→F 的试排场景。

check_score.py 采用首次发现缺陷时的 inputs/river.json，导出核验用的 PDF、翻页图、音频和时刻表；逐柱手算首末到达时间，验证四段 PCM 与非法输入。查看生成的 river-page 图，检查全部 16 行，包括 14 秒、20–30 秒是否碰到打击谱。v3-evidence/river-crop.png 是复验 V3 时的实测裁切。脚本始终回放出货对听与新对听，带 --whole-edition 时还完整顺序回放三乐章。SDL 输出到磁盘，无法据此评价真人听感。

原评目标分别为 P09 f7ce7fa68c27d5f13dac16e0b258f14dfe690a34、P10 4e50eb167fa1aed6a8a644d1699cc73695be6700、P11 0d27c4e89e7abed22e97778f706c63652306ef30。复验其他提交时，请将该提交对应的项目目录作为输入。

P11 V4 的打印复验使用 check_print.py，以仓库根和新输出目录为参数。它重建 River Knot 与独立密谱 North Quarry 的 PDF 和每页 PNG，并逐项核对纸上时间、双人坐标和完整提示。v4-evidence 保留原故障修正后的第 2 页、另一份六页谱的缩览及复验结果。
