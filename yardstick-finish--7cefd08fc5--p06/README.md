# Yardstick Finish · 让时终点

用三张 CSV 将小艇俱乐部单场混合船型比赛的冲线记录核对成暂定成绩。输入包括分组起航时间、艇号和本地 Portsmouth Number（PN）、终点观察。结果同时显示冲线序、修正名次和搁置原因。无需联网获取级别让时表。示例为原创虚构夜航赛，8 条艇、两组起航。

![两圈艇与三圈艇并列第一，右栏展示两圈艇的计时凭据](evidence/desktop-receipt.png)

## 直接体验

在本目录使用 Python 3.10+。日常使用只需 Python 标准库。

```bash
python yardstick.py serve --port 8765
```

打开 <http://127.0.0.1:8765>。点击 **Paper Gull** 可见金组 23:52 起航、次日 00:14 完赛。从开赛到冲线用时 1320 秒，两圈折算成三圈为 1980 秒，本地 PN 1100 再修正为 1800 秒，与 North Light 并列第一。选择 **By line sighting** 对照纸面冲线次序。切换 **Ordinary** 和三圈赛程后，Paper Gull 成为待处理艇。进入 **Edit race sheets** 可粘贴或载入三张 CSV。填上 Sea Glass 的 PN 后重新采用平均圈法，它的六圈会改变全场的共同圈数。从成绩表下方下载 CSV 或纯文本。页面保留本次打开期间的编辑，刷新将载入示例；持久保存请使用自己的输入 CSV 及导出文件。

```bash
python yardstick.py score examples/dusk --mode average --precision 1
python yardstick.py score examples/dusk --mode ordinary --course-laps 3 --precision 0.1
python yardstick.py score examples/dusk --mode average --precision 1 --format csv > result.csv
python yardstick.py score examples/dusk --mode average --precision 1 --format json > result.json
```

[原始输入](examples/dusk/) · [暂定公告](evidence/dusk.txt) · [机器可读结果](evidence/dusk.csv) · [窄屏成绩单](evidence/mobile-ledger.png) · [窄屏计时凭据](evidence/mobile-receipt.png)

## 原表与计算约定

三份文件放在同一目录，必须有以下表头（次序固定）。UTF-8，支持 BOM 和带引号的 CSV 值。外层空白会清理。艇号按字符串识别，保留前导零，区分大小写。记录序号按表头之后的 CSV 记录计数。

|文件|表头|含义|
|---|---|---|
|starts.csv|group,start|组 ID 唯一，起航使用实际 UTC 日期，例如 2026-07-11T23:45:00Z。|
|entries.csv|sail,boat,group,pn|艇号唯一，艇名、起航组、本地正数 PN。PN 可有三位小数。|
|finishes.csv|sail,finish,laps,status|带 UTC 日期的冲线时间（可含 1–3 位小数秒）、实际圈数、状态。FIN 表示完赛。RET、DNF、DNS、DNC、OCS、DSQ 均保留为无名次状态。|

- 平均圈法先识别所有可计分艇，再取其最大实际圈数 M。修正秒数 = 实际用时 × M / 实际圈数 × 1000 / PN。
- 普通赛由裁判给出同一赛程的圈数。只计指定圈数的 FIN 艇，修正秒数 = 实际用时 × 1000 / PN。
- 时间相减、PN 和所有乘除均用整数及有理数。最后一步才按公布精度 1、0.1、0.01 或 0.001 秒四舍五入，精确半格向上。按最终值排竞赛名次，如 1、1、3。并列艇按艇号展示。
- Line 按有有效时间戳的 FIN **观察**计序，包含尚待确认的艇和重复观察。同一时间的观察共享序号。纸上抄录顺序单列为 Record。重号艇会保留两条观察及其时间、圈数和行序，处理前不给名次。起航时间、原始冲线、局部倍率与精确分数可在凭据和机器导出中核查。
- 无记录、未知艇号、无有效本地 PN、缺组、日期不合法、非正用时、零圈、未知状态分别搁置。表头错误、列数错误、重复报名或重复起航组会阻止整次计算，避免误配。普通模式圈数为 1–9999；单条本地 PN 最多六位整数、三位小数。网页单次请求上限 4 MB。
- 目标是一个场次、同一计分船队及相同圈长。俱乐部另行判断本地航行细则、同 PN 调整、补偿、系列积分等事项。本版保留重复冲线，裁判可使用原表副本复核再重算。

## 参照与实际差距

三份领域资料均于 2026-12-02 阅读。实现、样例、文字与 CSS 旗号由本项目原创。链接供查证，未打包外部软件、PN 表或手册。

|材料与阅读位置|用于本项目的取舍|范围差异|
|---|---|---|
|[RYA · Portsmouth Yardstick](https://www.rya.org.uk/racing/portsmouth-yardstick)，What is the scheme / How the scheme works|以本地 PN 修正历时，PN 留空即提示计分员补齐。|RYA 还提供行政指导与基准表；本工具只接受现场输入。|
|[Isle of Sheppey Sailing Club · Race Results System Manual](https://www.iossc.org.uk/rrs/manual.php)，§2(d)、(f)–(h)、§8|对照登记、记绝对完赛时间、计算、打印与 CSV 流程；普通及最长圈公式在 §8 可核查。|原手册描述半格向下及顺序编号标平。这里显式采用半格向上、竞赛并列排名，不能冒称相同舍入规则。其保存部分要求有 PN；此处导出也保留缺 PN 的原记录。|
|[Sailwave · User Guide V16](https://www.sailwave.com/download/sailwave/Sailwave_User_Guide-2025%20V16.pdf#page=189)，How do I set-up average lap time racing / How do I print the elapsed and corrected times side-by-side|指定每艇圈数与起止时间，用最长圈归一后修正。凭据同时呈现原用时与修正值。|该产品有系列赛、多船队、成绩码和出版系统；本项目只发布单场暂定顺序。|

[四种设计取舍](stages/design.md) · [阶段实测与后续方向](stages/history.md)

## 验证

```bash
python stages/v0.py
python -B verify.py
```

完整浏览器回放可选。环境需 Python Playwright 及系统 chromium，或安装 Playwright 自带 Chromium。脚本启动随机本机端口，校验两种视口并向指定目录写入 PNG。

```bash
python -m pip install playwright
python -m playwright install chromium
python -B verify_browser.py /tmp/yardstick-browser-check
```
