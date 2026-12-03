# 五缕香札

> V3 已通过独立终验。[评审与版本](../_lab/batches/20261202-f76466f912/reviews/P10/README.md) · [批次运行记录](../_lab/batches/20261202-f76466f912/clean-run/README.md) · [同批作品与启动命令](../_lab/batches/20261202-f76466f912/README.md)

一席三轮的听觉记忆游戏。点「依次试听」，把五个位置听成同一种音色的记成同一个字。翻札可见两张纹及十对关系的得分。选「重听这两声」能对照错对。三札完成可收入本地收藏，亦可导出单个 SVG 折帖。

## 开始

从本目录运行 `python -m http.server 7110 --bind 127.0.0.1`，打开 <http://127.0.0.1:7110/>。需要支持 Web Audio 与原生 ES 模块的现代浏览器。「切换无声」在每一声出现期间显示相应节奏文字与点数。播放按钮可以暂停，再次按下从被打断的那一声继续。手机可点五个位置单独重听。

## 证据与边界

- `node evidence/v0/spike.mjs` 重跑划分与合成响度尖峰。[立项与参照](brief.md)
- `node scripts/check.mjs` 运行 52 × 52 判等、极端划分、音频峰值与 RMS、200 席难度及不重复抽取。[V1 数据](evidence/v1/core-check.json)
- 装有 Python Playwright、系统 Chromium（/usr/bin/chromium）时，`python scripts/browser_check.py --out evidence/replay` 会在临时回环端口启动，操作 1280×820 桌面和 390×844 模拟触屏，导出并解析 SVG，重载收藏。[浏览器实测](evidence/v1/browser-check.json)
- MediaRecorder 从同一个正在向浏览器音频目的地播放的 BufferSource 并联录音。FFmpeg 解码确认 466560 个采样、平均 -18.6 dB。[实播录音](evidence/v1/browser-playback.webm) · [解码](evidence/v1/audio-decode.txt)
- [桌面](evidence/v1/desktop.png) · [小屏操作](evidence/v1/mobile.png) · [错对复盘](evidence/v1/reveal.png) · [三札结算](evidence/v1/complete.png) · [实际导出](evidence/v1/sample-triptych.svg)

V1 完成了等价判定、随机三轮、逐声重听、成对纠错、收藏及导出。回听证据来自浏览器录音，未对人的主观辨识率做测量。收藏随浏览器站点数据保存，局中进度在刷新时重新开始。每轮的组标只影响所属关系。听觉材料、纸面、几何线纹与程序绘制的纸刻曲线为本项目原创，无运行时外部网络、字体或素材依赖。参考网页内容及其图片归各资料权利人，未收录其图片。V1 外部评审发现同分错答的信息损失，V2 的修正与 V3 增强见下。

## 折帖回听和易混练习（V3）

完成三札并收入收藏后，点「收藏 → 展开回听」。选一札听当时的五个声音，或点「练习易混音色」。每题听两声后再选同异。反馈给出这两种音色及原札中听混的位置，结束后可以只重练错题。无声节奏、停止、切换札和关闭均可在回听窗操作。

V2 起保存每札的五声真值、原样作答、十分制分数与错对。导出的 SVG 中可直接读作答、原纹、错对，其 metadata JSON 可还原音色 ID 与组选字。V1 旧折帖只保存真值和分数，仍可回听和导出。详见 [V2 修正](evidence/v2/changes.md) 和 [V3 实现与实测](evidence/v3/changes.md)。

- `node scripts/archive-check.mjs` 复验两个同为 6 分的不同错误作答及旧格式读取。
- `python scripts/browser_check.py --out evidence/replay` 重跑真实三轮、存档、SVG、重新开席和回听。
- `python scripts/study_check.py --out evidence/study-replay` 在移动浏览器从持久化的旧存档和同分反例存档执行回听和针对练习。录音工具需要 Chromium 的 MediaRecorder。[复听测试](evidence/v3/study-check.json) · [实播录音](evidence/v3/reader-playback.webm) · [小屏回听](evidence/v3/reopened-mobile.png) · [错题反馈](evidence/v3/practice-mobile.png) · [同分反例折帖](evidence/v3/same-score.svg)
