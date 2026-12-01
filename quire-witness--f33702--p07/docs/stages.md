# 阶段记录

## V0 · 保住叶位和材料身份

以来源明确的四位小帖和七位教学模型开工。先写手算断言，执行 `python3 -B -m unittest discover -s tests -v`，首次为缺少 witness 模块的红灯。实现叶位、材料节点、无向关系与可见对开，同命令通过 3 项。真实小帖第 2 位缺失，第 3 位仍为 f.72；教学帖位 5 的新叶和旧纸残根可以有不同配对。此时缺少可交付报告。

## V1 · 可携带的检视包

新增命令行查询、CSV 对开与展纸表、来源索引及 A4 结构图。3 个新的导出和反查测试首先因缺少 CLI 而失败，完成后全套 6 项通过。执行 `python3 -B quire.py export examples/cabinet.json evidence/cabinet`；结果见目录。XML 重读获得 8 个材料节点、3 条边，双叶的展纸与实际翻阅次序分开输出。对公开记录执行 `python3 -B quire.py locate examples/jesus-qd2.json --folio 72`，返回第 11 帖第 3 位，无确证边。尚待独立审查与长帖打印核验。

