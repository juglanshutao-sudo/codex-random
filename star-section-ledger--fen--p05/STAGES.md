# 迭代与复现记录

| 阶段 | 要解决的风险 | 实际变化与检验 |
|---|---|---|
| V0 | 空白对齐能否代表环表行 | 构造跨行、多词及分号文本。运行 [v0.py](evidence/v0.py)，确认单个三列表的首行已经读入下一记录。见 [原始输出](evidence/v0.txt) |
| V1 | 建立可运行的整套可追溯清单 | 实现词法扫描、块作用域、定宽环表、逐值半开区间和部分行恢复。Python 3.12.14，六项 [测试输出](evidence/v1-tests.txt)（包含 11 个异常子例），以及 [损坏输入诊断](evidence/damaged.txt) |
| V1 对照 | 真实数据是否被错误分格 | [Gemmi 逐值对照脚本](evidence/gemmi_compare.py)，0.7.4 与 wwPDB NA、跨行夹具的 44 个标量及 66 个循环单元格一致。见 [输出](evidence/v1-gemmi.txt)、[已测源码及样本摘要](evidence/v1.sha256) |

Gemmi 只用于开发对照。装有该版本的环境运行 `python3 evidence/gemmi_compare.py`。标准库验证执行 `python3 -m unittest discover -s tests -v`。现场独立审查由批次负责人另行安排。
