# 阶段与证据

## V0 · 面积吻合还能不能切

在引入搜索器之前，以固定锯缝独立枚举了全高双件的根切点。100 × 50、锯缝 2 的板材，49 × 50 的两件唯一位置为 49；两件 50 × 50 无合法切点。前者的成品与锯缝面积相加为 5,000 mm²。此试验只覆盖单刀、固定方向。[可执行探针](evidence/probe.py) · [实测输出](evidence/v0.txt)

```sh
python3 evidence/probe.py
```

## V1 · 端到端工单

实现多库存规格、数量和转向约束、贪心与有界精确决策、可持久化树、独立几何核验及打印版。柜体小单实测一共 5 刀，4 件成品，余料与整板分账。用布满锯缝的例子固定“零宽余料”语义。另有一例 8 × 5、锯缝 0 的订单，贪心失手，精确分支找到两块 4 × 2 和一块 5 × 2 的解。

用独立格点递推，从空集和整块成品出发，对每种小矩形枚举所有方向、所有整数切点，包括只有余料的一侧，并合并不重复件号的集合。252 组双件网格和 300 组固定种子的小单与生产实现逐一比较；制度不同的两个求解器给出一致判断。对每个可行输出再做面积、数量和几何回放。另测重复尺寸的不同编号、锁纹、不可行证明、预算耗尽、篡改证书、HTML 转义及真实 CLI 读写流程。[测试与对照实现](test_kerf.py) · [执行输出](evidence/v1-tests.txt)

示例 HTML 已由 Chromium 实际打印为 3 页 A4 PDF，共 3 幅裁切图、5 张表格。抽查第一页，纸面可读的母板、刀序、子板尺寸与交件编号一致。下面的可选重建脚本使用 Playwright 与 Chromium；版面复现时需有中文字体。尚未实物开料验证机台公差或操作时间。[打印脚本](evidence/print_demo.py) · [三页工单](demo/cabinet.pdf)

```sh
python3 -B -m unittest -v
python3 -B evidence/print_demo.py
pdfinfo demo/cabinet.pdf
```

## V2 · 细条可辨

独立评审在 V1 提交 `81808018a48515285a94259fdd02f1612e5a7def` 复验了柜体、面积逐格重绘及 144 个闭式一维判定。其新订单为 595 × 500 mm 单板，锯缝 5 mm，20 个单独编号的 25 × 500 mm 长条。原图保留 39 个板块与锯缝矩形，图内编号数为 0。作者用导出入口复现了此问题。[签署的独立报告](reviews/V1.md) · [初测输出](evidence/independent-v1.txt)

打印器现在按图号位数估算所需宽度，足够长的窄条可将文字转 90°。两种方向都容不下文字的小块在独立定位图中提示归属，附该件的绝对坐标与成品尺寸。零面积修边继续仅记入工单表。实际重印后原反例第一页 20 条均可读（1–9 横排、10–20 转向），翻转板材后的自动回归也读回全部 20 个编号。极小板块的十字定位只表示相对中心，区分相邻小块需以标注坐标为准。[评审输入](demo/strip-rack.json) · [修订版 PDF](demo/strip-rack.pdf) · [V2 测试实录](evidence/v2-tests.txt)

```sh
python3 kerf.py plan demo/strip-rack.json -o strips.plan.json
python3 kerf.py print demo/strip-rack.json strips.plan.json -o strips.html
python3 -m unittest -v
```
