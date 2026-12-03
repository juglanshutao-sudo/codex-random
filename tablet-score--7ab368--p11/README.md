# 四孔经纬

以两轮连续织样核对每一梭的表孔、斜向和每张卡的尾纱积捻。织带作者可以先选一梭，改整组卡的转法，再带独立 HTML 工作单到织机旁。首次打开即为可改的原创《山涧回纹》。
 
从「穿卡」选第 8 卡，调 A 孔色或起孔，再从「转序」把第 1 梭的卡 1–4 改为 B。查看「捻转」两轮的净转与峰值，保存工程并下载操作谱。工程文件记录每卡四孔、S/Z、近上起孔和每梭 F/B，方位图例随操作谱输出。

范围为 1–40 张满穿四孔卡，每轮 1–128 梭，每次仅可正转或倒转四分之一圈。织样显示表纱与斜向；张力、线径、实体机织差异须上机核对。

## 启动与核验

在本目录执行 `python3 -m http.server 8000`，浏览器访问 <http://localhost:8000/>。无需安装前端包。

模型核验用 Node.js 18+，执行 `node tests/v0.cjs && node tests/verify.cjs`。浏览器核验需 Python 3、Playwright Python 和系统 Chromium，执行 `python tests/browser.py`。[实测截图](evidence/desktop.png) · [演示文件](examples/ravine.score.html) · [研发阶段](ITERATIONS.md)。

## 参考与来源

| 已读参考 | 比较及可证差距 |
| --- | --- |
| [TURN — Tablet Weaving Studio](https://peterefrancis.com/turn/) | 阅读制图界面及说明里的反转重复表纱、孔位起始约定和导出项，逐卡核对首梭及换向梭 |
| [Keith Weaves，标准术语与观察方位](https://www.keithweaves.com/tablet-weaving-standard-terms-and-notation/) | 原作者描述左、右、近、远的观察位置和 S/Z 分歧，导出时保留相同的印刷说明 |
| [Tablet Weaving Draft Designer 作者教程](https://www.tabletweavingintheoryandpractice.co.uk/2021/02/getting-most-from-tablet-weaving-draft.html) | 阅读逐孔转角、经线穿向、草图格式和工作流；与自生成实操作业单逐行对照 |

程序、图形、示例及合成素材为本批原创，随附 [MIT 许可](LICENSE)。参考链接为原作者的资料。

## 在织机旁续织

打开“织机跟谱”，按大字工作单完成这一梭，再按“记为已织”。可退回一梭纠正记录，展开明细可核对各卡表孔、换向及已累积的四分之一转。跨越整轮后孔位及捻转连续。相同工程在本地刷新后可接着做。要更换设备，请下载含工程和进度的 JSON，另一台设备从“打开工程”读入。上限为 999 轮。改变设计后开启新的跟谱进度。[手机跟谱画面](evidence/mobile-v3-weave.png)。

## 本次交付的复验依据

六卡五梭复测保留组外转向 FFFBFF；可保存、重开并继续跨轮跟谱。 受验版本 `2d42a29bf62c`。[visual 复验](../_lab/batches/20261202-7ab3684e07cb/reviews/P11/visual/V3.md) · [批次复现入口](../_lab/batches/20261202-7ab3684e07cb/README.md)
