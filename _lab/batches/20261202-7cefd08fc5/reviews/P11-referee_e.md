# P11 独立评审

referee_e，普通项目外部使用者。批次 20261202-7cefd08fc5，V1 冻结提交 20037ad9。2026-12-03 在临时副本复验。

## 盲看

先打开真桌面和窄屏截图。砖红色高亮线能从挂线点追到末端，圆标和来线/去线文字相互对应。手机上其余线色较淡，局部具体交叉比整条走向难读。两图是不同编辑状态，终点不同不能单凭截图判为错误。

## 实操与实现

- 运行 `node tests/verify.mjs`、`python3 tests/browser.py --out /tmp/7ce-ref-e/art11`。实操点第二针，追踪 Copper。CT 时搭档为 Ochre，改 CTC、移到 24.5 mm 后改为 Flax。下载 JSON，在新的 390 px 浏览器上下文打开，搭档与新坐标恢复；导入重复使用出口的坏文件会报到第三步并保留原图。键盘 Enter 跳第 6 针成功。
- 运行 `node compile.mjs examples/sampler.json /tmp/7ce-ref-e/strip.svg > /tmp/7ce-ref-e/strip.json`，用 XML 解析器重开 SVG。纸宽 150 mm，13 个带标识的孔，标尺指令 `h20` 对应 20 mm。Copper 的工序记录为第 1、2、5、8 针，出口依次 S1.R、S2.L、S5.R、S8.L，与 CLI 给出的最终出口一致。未做实体打印校准。

## 未闭问题与复验

**高：Trace 把选线本应从下面穿过的交叉画到了上面。** 用内置 Copper selvedge，在第 1 针的 T 手势，Indigo 压过 Copper；比较“All threads”和“Copper”。将实际网页的 SVG 在工作坐标 (8.98, 13.2) 周围 0.1 × 0.1 单位裁成 100 × 100 栅格，取中心像素。完整图得到 `[68,94,141,255]` 即 Indigo，选 Copper 后得到 `[171,72,45,255]` 即 Copper。编译器 over 数组正确记录 Indigo 在上面，app.mjs 的 diagram 把选线最后绘制，并省略所有其他线的上跨盖笔。结果是在最重要的跟线模式里读反了交叉。请在追踪状态保留遮挡关系，例如让压住选线的那条灰线保有可见上跨边界。复验时要在选线应从下穿及应从上压的交叉各采样一次，并核对未参与此针的线仍可清楚跟踪。

## V3 独立复验 · 67badea9

referee_e 于 2026-12-03 先看桌面及 390 px 最终截图。新增 Hand movements 把四根线的前后顺序写在图上，Twist 明示两组压线关系；小屏能同时读到关系和选线下划线。

**关闭 V1 跟线时颠倒上下关系。** 以原评审脚本 `python3 /tmp/7ce-ref-e3/probe.py` 在 (8.98, 13.2) 重取样，完整图的 RGB 为 (68,94,141)，追踪 Copper 时是压在其上的灰线 (169,173,156)。`python3 tests/crossings.py` 的另一交点 (10,14.1333) 在 Copper 应压住 Sage 时保持铜色 (171,72,45)，非参与线 Plum 也保有自己的路径色。五处检查均相符。

**新编辑和三种输出。** 选择 Pine，将第 5 针改为单一 T，x 改为 22.75 mm，应用后下载 SVG、工程 JSON 和独立 HTML。重新打开 SVG，S5 孔的 cx 为 22.75。刷新浏览器后重开 JSON，第 5 针仍为 T、22.75。把本人下载的 HTML 作为独立页面打开，第 5 节实际包含 Copper over Ochre、Flax over Pine、22.75, 33 mm 和 Pine leaves S5.R with Flax，与手势面板吻合。另运行 `python3 tests/lesson.py --out /tmp/7ce-ref-e3/lesson`，33 个停留位置可往返浏览，原讲义 24 个动作，改第 2 针后离线讲义 25 个，PDF 生成成功。结论为本轮复验通过。物理纸样比例仍需打印实测。
