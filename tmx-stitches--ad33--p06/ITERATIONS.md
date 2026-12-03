# 迭代记录

## V0 · 分离段内配对与跨语身份

用 examples/parcel.tmx 构造同一英文原句的法语换序、德语漏闭合，以及三个语种均无外部锚点的占位符。实验脚本 experiments/v0.py 直接解析 XML，分别保存每段的 x 顺序及无法抵销的 i 号。运行 `python -B experiments/v0.py` 得到 evidence/v0.json 中的六条原始记录。法语的 x 从 1、2 换为 2、1，完整配对数相同。德语独有未闭合 i=7。后三条各含一个空锚点。此阶段只扫描平级代码，未检查方向、子流或输出定位。

## V1 · 可交付的逐语种检查

增加独立 CLI stitches.py，按 TU 流式处理，拆开作用域、配对、跨语言多重集及带理由的例外。在 JSONL 和 CSV 里保留原译片段与标记路径。新增灯具 TMX、示例例外和独立验证命令。15 项自动测试从正常重排覆盖到嵌套、孤立代码、语种重复和截断输入，详见 evidence/tests.txt。两份公开实际输入都以固定版本 SHA-256 核对，349 个语言对记录的实测计数保存在 evidence/upstream*.json。Heartsome 语料的 773 个完整局部配对均缺 x，印证按 i 跨语匹配会超出可证明范围。原生代码语义、完整 DTD 有效性及多个匿名代码之间的联合最优匹配留给人工复核或专用验证工具。

## V2 · 恢复跨语子流层级

复现 formats_review/P06.md 的 tooltip 反例。对同一输入，V1 将法语从提示文本挪到正文的 x=2 判为 pass。examples/tooltip.tmx 保留该源译对并新增德语、另一种所有者迁移和缺锚样本。修改 stitches.py 时为每个代码保存 sub 的祖先链；段内 i 只用于配对，跨语层级按所属代码的外部 x、类别和 it 方向核对，ept 的所有者锚点通过配对获取。深度或可识别的父代码改变时报告 difference。匿名父代码、同一父代码内多个无独立身份的子流需要复核。整体换序与子流内代码换序通过。

原始对照为 [V1](evidence/review/v1-before.jsonl) 和 [V2](evidence/review/v2-after.jsonl)。五个语言对里，两项原先的 pass 变为明确的子流变化，两项合法重排仍通过，一项缺锚仍待核并记录原因。新增的边界覆盖多层嵌套、同级 sub 歧义、闭合标记内的 sub 与重编 i；[20 项测试](evidence/review/v2-tests.txt) 通过。无内联锚点的纯文本迁移保留给人工核对。

## V3 · 从报告回到原件中的标记

对照 OmegaT 标签检查的原文定位工作流，为 CLI 增加 --locations。Expat 与 ElementTree 消费同一批原始字节，记录 TU、seg 及内联代码打开位置，并将发现直接关联到各侧行、列和字节偏移。每次处理完当前 TU 即释放位置表。CSV 也保留相同的坐标与两侧子流链。默认审计仍可使用原来的命令。工具提供原件定位和复查，编辑操作在使用者选择的编辑器中完成。

以 V2 的 tooltip 法语行对照，原报告只能指向 seg/ph[1]/sub[1]/ph[1] 与 seg/ph[2]；V3 直接给出原文件第 6 行第 52 列和第 7 行第 52 列。[机读 JSONL](evidence/review/v3-locations.jsonl) · [CSV](evidence/review/v3-locations.csv)。运行 `python -B experiments/review.py` 从干净目录逐字节重现三份导出，校验 24 个标记位置，并确认截断输入退出 2 且既有报告完整保留。[复现记录](evidence/review/replay.json)

[25 项测试](evidence/review/v3-tests.txt) 覆盖中文及非 BMP 字符、UTF-8/UTF-16 BOM、CRLF、XML 注释中的伪标签、实体引用、跨读取块的大标签和缺少语段。两个固定版本上游原件复算共 349 项，统计与 V1 一致。[Heartsome 复算](evidence/review/upstream-import.json) · [Maxprograms 复算](evidence/review/upstream-export.json)。坐标对应本次读取的原始文件；一个实体扩展出多个标签时，它们可能共用实体引用的物理位置。
