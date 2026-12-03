# P07 独立评审

评审 ID referee_d。基线 8acee7da。先开 desktop.png、mobile.png，再看实现。

盲审首印象：片名、卷号和放映钟的层次分明。跨午夜标出 +1 day，窄屏把表格变成逐条可读的卡，检查提醒与内容清楚分隔。卷内缩写配有全称。控件中的 Legacy marker trim 缺少选择语境。

## 主流程及导出

在冻结副本运行 `python verify.py`，8 项通过。运行 `python capture.py /tmp/refd-P07shots`，1280×920 与 390×844 均完成上传、次日提示、下载 JSON 后重新解析、切换打印样式和错误输入检查。样例卷 2 的 FFEC 为全片 12 秒、画面单位 168、次日 00:00:05。打印检查限于浏览器打印媒体样式。

## 需修正：空画面时长导致全片提示推迟

在样例中仅把卷 1 的 `<Duration>240</Duration>` 改为 `<Duration/>`，用相同 CLI 生成 JSON。也可用下列命令直接重现。

```sh
sed 's|<Duration>240</Duration>|<Duration/>|' examples/midnight.xml > /tmp/empty-duration.xml
python cuecard.py /tmp/empty-duration.xml --start 23:59:53 --format json
```

实际成功生成 21 秒场记卡，卷 1 的 picture_duration=264，duration_basis=Duration。卷 2 的 FFEC 推迟到第 13 秒。诊断仅列原样例卷 2 的缺省提醒。空字段被当作剩余时长，但来源又被标为明确给出的 Duration，放映员无法据此辨认是否能相信计算。复验要求：拒绝显式空时长并定位卷 1；真正省略时长时仍按已说明的回退方式生成并提醒。

## V3 独立终审（2cd71d8b）

打开 V3 桌面、手机场记卡与换版截图后，复测冻结副本。Legacy 选项已有旧轨适用条件；手机能并列阅读新旧时刻及对应依据。

- **空时长问题已关闭。** 重做 V1 的 sed 替换再运行同一 CLI，退出码 2，明确报出 `cuecard: Reel 1: Empty Duration`，没有生成场记卡。原样例真正省略卷 2 Duration 时仍按剩余长度生成、显示原因，FFEC 仍为 12 秒。
- **新版换片核对通过。** 运行 `python verify.py`，18 项通过；`python capture.py /tmp/refd-shot-v3-p07` 在两种屏宽分别上传两份 XML，验证候选 FFMC 歧义、JSON 下载与打印样张。用 pdftotext 重开新生成的 revision-print.pdf，可读新旧片单 ID 及逐行时间。另按 README 的双片单 CLI 把首帧设为 2028-02-29T23:59:53，重新解析导出的 JSON，FFEC 的旧、新日期同为 2028-03-01，时间为 00:00:05 与 00:00:07，时间差 2 秒，状态计数 moved=2、ambiguous=1、unchanged=1、added=1、removed=1。

在规定的 2D CPL 范围内通过，未覆盖影院实机和实体打印。
