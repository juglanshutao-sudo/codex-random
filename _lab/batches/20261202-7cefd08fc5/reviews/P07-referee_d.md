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
