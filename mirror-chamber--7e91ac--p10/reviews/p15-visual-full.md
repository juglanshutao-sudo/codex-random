# P15 独立盲看与端到端审查 · V1

审查人 P15，未参与此项目实现。冻结提交 e2e124da5e83d391fd4d88dccb86668416137a96，运行目录 /tmp/p15-review/p10。

先于 README 和源码阅读，以 view_image 打开 edition.png、plate-02.png 和 plate-02-order-proof.png。米色纸边和同一套蓝绿色水面、暖红色圆灯使三张连贯，白鸟在缩图仍能辨认。中幅两只面对面的白鸟、岸线闭环是最清楚的重复证据。左幅最易先读成有主体的叙事，右幅反向动态清楚。反射阶数图中不断变色的三角构成和鸟的剪影有效；脱离说明页面时，观者无法从单独的印样查出各色具体阶数。

`python -B -m unittest -v` 实测 6 项通过。`python -B edition.py examples/estuary.json /tmp/p15-review/full --width 720` 打印三幕；`diff -qr evidence/estuary /tmp/p15-review/full` 零差异，检查包含所有 PNG 与轨迹 JSON。源码逐层选择先命中纸景或折返，使用真实遮挡，证据能核对，而非简单旋转一张图。

需改善的实际反例：支持的宽度 160 下，两端页脚共需 268 px 但可用 160 px。输入允许 32 个 W 做标题，以对应 Pillow 字体测得该标题在 160 px 图场宽为 672 px，在 720 px 图场宽为 1344 px。可用 `ImageFont.load_default(size=max(22,round(w*.061))).getlength("W"*32)` 重现。源码直接固定字号、坐标绘制，导致页脚重叠和标题截断。建议分别为窄版和长标题做分行或合适字号，并补实际文本包围盒的测试。次优先为阶数印样附可独立阅读的色票/图例，原始逐像素值保留。未检验物理镜面厚度或印刷设备的实际油墨。
