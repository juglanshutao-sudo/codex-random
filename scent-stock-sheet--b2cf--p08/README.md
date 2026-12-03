# 调香母液换算称量单

[V3 独立复验与冻结版本](REVIEW.md)

同一张 10.00 g 原配方中，1.00 g、10% 的 Ambroxan 提供 0.10 g 净香料。换用 20% 母液后只需称 0.50 g，差出的 0.50 g 可以补加载体。换用 5% 母液时则超出目标批重 1 g。程序会列出造成超量的材料及可达到的最高净香料占比。

从本目录运行 `python -B stock_sheet.py` 即可看七行配方的换算。只需 Python 3.9+ 标准库。[默认称量单](demo/weigh.txt) · [逐料 CSV](demo/weigh.csv) · [可复算 JSON](demo/weigh.json)

1. 准备 UTF-8 CSV，列名参照 examples/perfumate.csv。质量单位为克，浓度为质量百分数。原料含多行时以净香料名称汇总，保持未知载体单列。
2. 运行 `python stock_sheet.py examples/perfumate.csv --template --out bottles.csv`，填写每种材料实际选用的瓶浓度和载体。
3. 运行 `python stock_sheet.py examples/perfumate.csv --stock bottles.csv --batch 10 --step 0.001 --carrier DPG --format csv --out weigh.csv`。按实际天平分度查看近似净量和各材料误差。可用 --strength 指定目标净含量百分比。
4. 用 examples/stock-weak.csv 替换库存表可重现超量。诊断退出码为 3，输入错误为 2。保留原配方、库存选择和导出的单据可离线复算。载体类别及气味替代性需要使用者判断。

## 需求和对照

- Institute for Art and Olfaction 的 Working with Scent 记录了配方试作、稀释液和称量工作流。这里把不同瓶浓度显式换算成净香料和带入的载体。[工作手册](https://artandolfaction.com/wp-content/uploads/2024/10/2024_IAO_PRIMER_.pdf)
- PerfuMate 的七行公开模板同时给出原料、克数和浓度。示例保留这些事实数值用于互操作检验，净香料合计 8.65 g，载体合计 1.35 g。生成的库存替换是本项目的演示选择。[原始模板](https://perfumate.app/perfume-formula-template.csv)
- Perfumer & Flavorist 对稀释溶液和微量称量的讨论指出，浓度和天平分度会限制实际称量。程序给出逐行净量误差，并对无法执行的任务保留诊断。[文献](https://img.perfumerflavorist.com/files/base/allured/all/document/2016/02/pf.0005.pdf)

V0 先检查强瓶、弱瓶两组手算真值。[试验](evidence/v0.md)。V1 增加库存勾稽、换批、天平分度、可回读单据和原子文件替换。上述需求由公开资料支撑，实物试配和嗅评未实施。运行 `python -B -m unittest -v` 核对公开样本、可行/不可行边界、模板往返及错误输入后的文件完整性。

## 精度及固定批重

V2 依据独立评审修复高精度浓度经库存模板回读时发生的舍入。模板原样保留有效的小数数值；JSON 的有限十进制精确输出，其余有理数用分子/分母字符串保留。文字单和称量 CSV 中的显示数值用于阅读，精确复算以原始 CSV 和 JSON 为准。

V3 在全部瓶都须取最近分度、保留正剂量的约束下，考虑半格时上下舍入同样接近。若所有半格先向上会超出目标批重，则按原配方顺序对符合条件的半格向下取整，直到批重可行；仍超重时保留诊断。对 0.15、0.15、0.70 g 三瓶和 0.10 g 分度，可称 0.10、0.20、0.70 g。JSON 的 ties_rounded_down 可追踪取舍。每瓶偏离理想量最多半格；涉及实际操作时使用者仍应核对微量配方容许误差。[修订验证](evidence/v23-tests.txt)
