# 迭代与复现记录

| 阶段 | 要解决的风险 | 实际变化与检验 |
|---|---|---|
| V0 | 空白对齐能否代表环表行 | 构造跨行、多词及分号文本。运行 [v0.py](evidence/v0.py)，确认单个三列表的首行已经读入下一记录。见 [原始输出](evidence/v0.txt) |
| V1 | 建立可运行的整套可追溯清单 | 实现词法扫描、块作用域、定宽环表、逐值半开区间和部分行恢复。Python 3.12.14，六项 [测试输出](evidence/v1-tests.txt)（包含 11 个异常子例），以及 [损坏输入诊断](evidence/damaged.txt) |
| V1 对照 | 真实数据是否被错误分格 | [Gemmi 逐值对照脚本](evidence/gemmi_compare.py)，0.7.4 与 wwPDB NA、跨行夹具的 44 个标量及 66 个循环单元格一致。见 [输出](evidence/v1-gemmi.txt)、[已测源码及样本摘要](evidence/v1.sha256) |

Gemmi 只用于开发对照。装有该版本的环境运行 `python3 evidence/gemmi_compare.py`。标准库验证执行 `python3 -m unittest discover -s tests -v`。现场独立审查由批次负责人另行安排。

## V2 · 修复版本识别

独立审查在 V1 发现普通注释以 `#\#CIF_2.0draft` 起头时整份合法数据被丢弃，带 UTF-8 BOM 的 CIF2 真魔数又被当作损坏的 CIF1。作者在原实现复现两种结果，依照正式版本标记后必须紧随空白的条件，增加可选 BOM 及准确边界。在命令行回归测试中，前者保留 `data_one/_x=7`，后者与无 BOM 真魔数仅产生 unsupported-version。7 项测试通过。[原始测试记录](evidence/v2-tests.txt) · [独立评审](../_lab/batches/20261201-fen-781d/reviews/P05-review.md) · [IUCr CIF 2.0 §3.3](https://journals.iucr.org/j/issues/2016/01/00/aj5269/)

## V3 · 逐列交接

针对整理人员审一列时需要遍历完整清单的操作成本，新增 `--column BLOCK TAG`。一份独立可保存的列清单给出原文切片、语义值、两端位置及源文件 SHA-256。数据或选择有歧义时保留原因。对包含 42 个标量及 3 张表的真实 NA.cif，只导出指定标签的 7 个格；对跨行样本导出 3 个格。回归测试再次打开样本，按半开区间逐个切片，验证源文件摘要及十个原文范围。病态用例分别检验残缺行列中已读的 5 和完全缺失的格，重复标签返回选择错误。9 项测试通过，另重跑 Gemmi 两个样本的 110 个值。[最终测试输出](evidence/v3-tests.txt) · [列清单](evidence/column.json) · [最终摘要](evidence/v3.sha256)
