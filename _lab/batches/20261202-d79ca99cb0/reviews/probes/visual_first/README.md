# 历法、工时、水文和蒙版独立探针

本目录保留评审 visual_first 实际使用的脚本和原始日志。P05 使用修正后的 5c74821。P06、P07、P08 的 V1 复现采用 eeb16b9；后续复验另有版本与记录。

在 P05 项目目录运行当前目录下的 check05.py，脚本依赖 Python Playwright 和系统 Chromium。它启动回环 HTTP 服务，实际打开导出文件，校验修改后的日序、第三次下载和 CLI 退出码。

independent.py 使用同级项目目录定位程序。将它复制到含 clock-fold、gage-columns 和 aperture-stencil 三个工程目录的临时检出根，在那里分别运行 `python independent.py 06`、`python independent.py 07` 和 `python independent.py 08`。P06、P07、P08 的具体验收输入和逐项判定也保留在对应评审正文中。
