# 独立审查 · P12 / 算法、SDK 与证据

审查者负责 P12，未参与 P14 实现。冻结 V1 为 091286bf2d82d3ee15037367035533b284c1b682，复制到 /tmp/p12-p14-review，于 2026-12-02 运行。

- `python3 -B -m unittest -q`，5 项通过。执行 `python3 -B tile.py apply examples/medallion.tile r90 2 3 | cmp - examples/turned.tile` 与 `python3 -B tile.py analyze examples/diagonal.tile | cmp - evidence/diagonal.json` 均完全一致。`python3 -B tile.py verify examples/medallion.tile examples/counterfeit.tile evidence/difference.json` 返回 {"verified": true}。
- 独立以格点为索引，对每个图像将单格移位、沿两轴反射、方格再交换坐标得到的邻居广度遍历。6×4 交错条纹 ABABAB/BABABA/ABABAB/BABABA 有 2 个不同像，稳定子阶 48；非对称 4×4 ABCD/BACD/DCBA/ADBC 有 128 个像，稳定子阶 1；7×1 ABCACBA 有 7 个像，稳定子阶 2。三个规范形及轨道大小均与作者实现吻合。
- **SDK 输入反例需修复。** README 公开了 Python 的 analyze、compare、verify 等接口，规范形及 JSON 输入使用数组。实际用 `analyze(["AB","BA"])` 返回 ZeroDivisionError，`compare(("AB","BA"),["AB","BA"])` 返回 RuntimeError: equal canonical forms without a transporting motion；`verify(("AB","BA"),["AB","BA"],{"equivalent":True,"witness":{"op":"id","dx":0,"dy":0}})` 返回 False。原因是图像为 tuple 而合法的列表与它比较不等。建议统一公开入口的图案表示、矩形/字符/容量校验；将 analyze 返回的 canonical 直接回传 SDK，作为回归测试。
- 深化建议：当前工具能分类一个输入格图。按 Burnside 引理，将每个置换的循环个数 c 映到固定着色数 q^c 后求平均，可计算给定形状与颜色数的总类数，覆盖无法逐张穷举的面积。可用现有 3×3 二色 26 轨道及薄格作独立标定。

对有效 tuple 输入，上述跨尺寸算例与文档一致。此次核查了 CLI 与公开 Python 接口，未将所有 4×4 多色着色逐张穷举。

## V3 独立复验 · 2026-12-02

冻结 6dc207e27ce2f7101f85355a019c9a590a285417，在 /tmp/p12-p14-v3 使用新副本。原三个 SDK 反例重跑，analyze 数组返回轨道大小 2，tuple 与数组比较生成恒等见证，verify 针对同一见证返回 True；把 canonical 数组直接送入 compare 同样返回恒等见证。执行 `python3 -B -m unittest -q` 得到 7 项通过，`python3 -B tile.py count 3 3 2 | cmp - evidence/count-3x3.json` 逐字节一致。另将 3×2 三色的 729 种着色逐张用行交换、列正反读和三种列偏移取字典序最小，独立计算到 92 类。CLI `count 3 2 3` 报告有效群阶 12，循环数 1/2/3/4/6 的频数 2/2/4/3/1，类数 92。V1 接口问题已经关闭，新计数功能通过这组独立穷举，独立复验通过。
