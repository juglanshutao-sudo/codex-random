# 有址表窗 · ODS Sheet Slicer

在 Calc 工作簿中选定一个 A1 矩形，查看每个格子的原始地址、储存类型、合并来源与公式缓存。它适合在迁移表格时核对“为什么这一格看起来是空的”。样本中 `Shipments!B1` 被 A1 的合并区域覆盖，D1 是显式空格，F1 没有对应单元格节点。[示例输出](evidence/example.txt) · [Calc 工作簿](examples/dispatch.ods)

仅需 Python 3 标准库。在项目目录运行：

```sh
python ods_slice.py sheets examples/dispatch.ods
python ods_slice.py slice examples/dispatch.ods --sheet Shipments --range B1:F4
python ods_slice.py slice examples/dispatch.ods --sheet Shipments --range A1:F4 --format json
python -m unittest discover -s tests -v
```

解析器逐行读取 ZIP 内的 content.xml，把重复行与列的跨度先与窗口求交。窗口外的合并起点仍能解释窗口内的覆盖。JSON 区分 `missing`、`blank`、`covered` 和有内容的 `cell`。数值保留原文件的词法表示，公式表达式与已有缓存分别输出，无重新计算。一次可提取最多 50,000 个地址；嵌套子表、样式重现与跨文件计算不在支持范围内。

正常流程用 LibreOffice 输出的工作簿及其可读 FODS 来源核对。压力样本有 1,048,576 行和 16,384 列的逻辑重复表示，只提取末端四个地址。小表另与稠密展开的独立结果逐格比较。命令对未知工作表、反向范围及无效格式返回错误，输入文件保持只读。[十项测试](evidence/v1-tests.txt) · [需求报告、ODF 规范与参照实现](docs/research.md)
