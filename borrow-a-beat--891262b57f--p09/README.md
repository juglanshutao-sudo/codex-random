# 把一拍借给我

两人共用一条节奏。甲敲木块，乙敲杯沿。先各听自己的声部，再把其中一击交出去，合听同一句节奏怎样换了说话的人。四段原创短作依次是《递出》《应答》《穿梭》《归还》。首段末尾的两击由乙接住，第三段改成交替追逐，末段甲只留开头两击。

## 排练

在此目录运行以下命令，打开 http://127.0.0.1:8000 。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

1. 从原作的 113 BPM 开始。在「试听声部」选择甲独练，听完四声准备拍后敲自己的点。乙用同一方法排练。可把速度调到 45 至 200 的任一整数。
2. 在《穿梭》点第一格，实心圆（甲）会变成空心菱形（乙）。切为双人合奏，比较交接前后。可用键盘 Tab 选中击点、Enter 转让，撤销和重做可回到改动前。
3. 「改写动机」对全部四段增删同一位置的起音；「交接击点」只改当前一段。一个声部可整段休止。每条动机至少保留一击。
4. 「下载排练包」导出七个文件。两人各取一条单声道 WAV 并保持原始文件头，或各打开一张单声部 HTML 点击打印（也可另存 PDF）。每个小节四拍、每拍四格，从左往右读。合练时先同数一小节，再循四段谱演一遍。
5. 当前浏览器会记住谱面，存谱 JSON 可换设备排练。打开排练包的 composition.json 可以继续改编。误载入可撤销，坏文件会保留现有作品。

已有完整原作包可直接解压使用。[示例排练包](examples/borrow-a-beat.zip)

## 音轨、谱面与交接

| 文件 | 排练用途 |
|---|---|
| part-A.wav、part-B.wav | 甲、乙各自 22,050 Hz、16 位 PCM。前四拍共用准备音；正文只保留本声部。 |
| duet.wav | 同一时钟，甲在左耳、乙在右耳；单扬声器播放时两人可共听。 |
| score-A.html、score-B.html | 自包含分谱，标出十六分细分、每段击数与整小节休止。 |
| cue-sheet.csv | 每击的小节、格位、归属、WAV 内从零开始的样本编号。 |
| composition.json | 四个 16 字符串，A 与 B 表示归属，减号为休止；拍速和两种音色同时保留。 |

十六分音符落在 `round(格序 × 22050 × 60 / (4 × BPM))`。格序从准备小节的第一格算起。各段按同一时钟向前计数。试听也播放这一批 PCM。每个声部用两种衰减泛音加短瞬态合成；木块与杯沿适合听交接，掌根与指扣提供另一组音色。在按键设备实测了真实 Web Audio 的非零输出。声音在两名真人之间能否稳定接上、扬声器或蓝牙的输出延时，都需由演奏者现场验证。

## 设计与依据

目标是两名共享桌面、手掌或任意两种敲击材料的表演者。核心假设是，单独拿走一条可数的声部可以帮助双人练习。需求判断来自作品研究和任务分析，未进行用户访谈或真实双人试演。

| 视觉方向 | 设计取舍 |
|---|---|
| 圆形轮盘 | 扇形沿圆周表示周期，读纸谱时需要另外学习起点与方向。 |
| 两张对坐的演奏卡 | 对桌而坐时易辨自己的声部，同一时刻的两击归属难以在一屏比较。 |
| 录音台双轨波形 | 能看到声音长短，弱化了可点、可数的十六格。 |
| 印刷乐谱与交接线路（采用） | 第一屏展示四拍十六格，甲乙以不同几何形状辨认。连线反映当前配谱，窄屏保留每拍四格，纸谱独立读数。 |

设计采用 Codex Designer 指定原生分支的四向视觉比较、首屏实际操作、截图视觉验收。编辑区用纸色与墨色，实心圆为朱红，空心菱形为靛蓝，选中与键盘焦点分开显示。先检查截图，再检查功能与保存结果。[原生设计说明](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/SKILL.md) · [设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/design-methodology.md)

2026-12-01 核查三份作品资料，只借鉴创作方法。节奏、音色、线形与排版均在本项目重新创作。

- 安德里森在《Hoketus》节目注中说明两支相同编制的乐队作互补击奏。这里两人可自由转让同一原作的起音，每次转让都随音轨导出。[Boosey & Hawkes 作品页](https://www.boosey.com/pages/cr/catalogue/cat_detail?=&langid=1&musicid=1542)
- 赖希《Clapping Music》的固定型与另一人每次改变起点的做法，使重音关系变化。这里固定全体起音，通过换人获得对照。[LA Phil 节目注](https://www.laphil.com/works/clapping-music)
- IRCAM 关于赖利《In C》的分析讨论了共同脉冲和演奏者对模块的处理。这里四段各一小节，选择集中在交接位置；独练者用同一准备拍对齐。[IRCAM 作品分析](https://ressources.ircam.fr/en/composer/terry-riley/workcourse)

## 复现与交付边界

浏览器运行只使用原生 JavaScript、Canvas 2D、Web Audio 和系统字体，不加载网络素材。离线提供了演示包。项目源码与原创示例按 MIT 许可，参考作品的谱例、音频、图像均未收录。可选测试环境为 Node.js 18+、Python 3.10+、Python Playwright（Apache-2.0）和 Chromium（BSD 及其组件许可），运行产品无需安装测试依赖。

```sh
python tests/v0.py
node tests/audio.js
python tests/browser.py
```

浏览器测试会自动启动仅监听本机的临时 HTTP 服务。可设置 `CHROMIUM` 指定浏览器，使用 `python tests/browser.py --evidence /tmp/beat-results` 将结果写到其他目录。输出包含 WAV 真值比对、三个试听的非零峰值、窄屏触控、打印管线与恢复操作。[阶段记录](STAGES.md) · [桌面截图](evidence/desktop.png) · [窄屏截图](evidence/mobile.png) · [浏览器结果](evidence/browser.json)
