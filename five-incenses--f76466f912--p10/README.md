# 五缕香札

一席三轮的听觉记忆游戏。点「依次试听」，把五个位置听成同一种音色的记成同一个字。翻札可见两张纹及十对关系的得分。选「重听这两声」能对照错对。三札完成可收入本地收藏，亦可导出单个 SVG 折帖。

## 开始

从本目录运行 `python -m http.server 7110 --bind 127.0.0.1`，打开 <http://127.0.0.1:7110/>。需要支持 Web Audio 与原生 ES 模块的现代浏览器。「切换无声」在每一声出现期间显示相应节奏文字与点数。播放按钮可以暂停，再次按下从被打断的那一声继续。手机可点五个位置单独重听。

## 证据与边界

- `node evidence/v0/spike.mjs` 重跑划分与合成响度尖峰。[立项与参照](brief.md)
- `node scripts/check.mjs` 运行 52 × 52 判等、极端划分、音频峰值与 RMS、200 席难度及不重复抽取。[V1 数据](evidence/v1/core-check.json)
- 装有 Python Playwright、系统 Chromium（/usr/bin/chromium）时，`python scripts/browser_check.py --out evidence/replay` 会在临时回环端口启动，操作 1280×820 桌面和 390×844 模拟触屏，导出并解析 SVG，重载收藏。[浏览器实测](evidence/v1/browser-check.json)
- MediaRecorder 从同一个正在向浏览器音频目的地播放的 BufferSource 并联录音。FFmpeg 解码确认 466560 个采样、平均 -18.6 dB。[实播录音](evidence/v1/browser-playback.webm) · [解码](evidence/v1/audio-decode.txt)
- [桌面](evidence/v1/desktop.png) · [小屏操作](evidence/v1/mobile.png) · [错对复盘](evidence/v1/reveal.png) · [三札结算](evidence/v1/complete.png) · [实际导出](evidence/v1/sample-triptych.svg)

V1 完成了等价判定、随机三轮、逐声重听、成对纠错、收藏及导出。回听证据来自浏览器录音，未对人的主观辨识率做测量。收藏随浏览器站点数据保存，局中进度在刷新时重新开始。每轮的组标只影响所属关系。听觉材料、纸面、几何线纹与程序绘制的纸刻曲线为本项目原创，无运行时外部网络、字体或素材依赖。参考网页内容及其图片归各资料权利人，未收录其图片。独立评审待进行。
