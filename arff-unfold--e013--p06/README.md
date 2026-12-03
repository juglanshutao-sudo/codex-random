# 默认值账本

把稀疏或密集 ARFF 展开为完整 CSV，同时保留每个单元格的来源。交接数据时，整理者可以回答“这一列的 0 有多少是文件里写的、有多少是格式补的”。

在此目录运行，使用 Python 3.10+ 标准库。结果目录由程序新建，其父目录须存在。

```sh
python3 -B unfold.py examples/monitor.arff result
python3 -B -m unittest discover -s tests -v
python3 -B evidence/check_demo.py
```

已生成的示范位于 [站点数据 CSV](demo/monitor/data.csv)、[逐格来源](demo/monitor/origins.csv) 和 [属性字典](demo/monitor/dictionary.json)。真实公开数据有单独的 [Lenses 展开结果](demo/lenses/data.csv)。

## 一次交接

[站点样本](examples/monitor.arff) 首行显式记录了水深 0，第二行用 `{}` 表示所有属性取默认值。打开 `data.csv`，两行水深都显示 0。对照相同位置的 `origins.csv`，前者为 `explicit_zero`，后者为 `implicit_zero`。再查看水深属性的 `counts`，5 行合计有 1 个显式零、3 个隐含零和 1 个显式缺值。

| 来源码 | 原始输入情形 | CSV 值 |
|---|---|---|
| explicit_missing | 裸问号 | 字典的 `missing_csv` |
| implicit_zero | 稀疏行省略数值属性 | 0 |
| implicit_first | 稀疏行省略名义属性 | 声明的首个标签 |
| explicit_zero | 文件写出值为零的数 | 输入拼写，如 -0 |
| explicit_first | 文件写出首个名义标签 | 对应标签 |
| explicit_other | 其余显式数值或标签 | 输入数值拼写或解码后的标签 |

两张 CSV 共享行列顺序和 UTF-8 编码，带逗号、换行或双引号的字段使用 CSV 引号规则。字典保留 ARFF 列序、零起始索引、声明类型、按原顺序列出的枚举、默认值、各来源计数及密行/稀疏行总数。每列六项计数之和等于实例数。缺值标记默认为 `?`。若任何名义字典已有该标签，就选取第一个空闲的 `?~1`、`?~2` 等。样本的字面标签 `'?'` 读回为 `?`，真正缺值读回为 `?~1`。

## 输入约定与错误

- 支持 UTF-8（含 BOM）、每行一条实例、大小写无关的声明、单/双引号、行注释和行尾注释。引号内支持反斜杠、引号、百分号和 `n/r/t/b/f` 转义。CSV 中的空标签保留为空字段。
- `numeric`、`integer`、`real` 都接受十进制及科学计数法，依 Weka 读取方式把 `integer` 看作数值类型。显式数字保留原始精度和表示。密行可用逗号或制表符，稀疏行使用严格递增的零起始索引，允许混合表示及全默认空行 `{}`。
- 当前支持数值和名义枚举。遇到 STRING、DATE、RELATIONAL、权重、其他转义或非十进制数值时报错。稀疏索引重复、越界、行宽错误、非法标签等会给出输入行号。已有目标目录会触发错误。程序先写到同一父目录的临时区，全部校验通过后一次发布。
- 按行解析，工作内存由属性字典和当前行决定。两张 CSV 都会写齐所有单元格，磁盘空间随行数与列数的乘积增长。当前没有大规模速度或磁盘基准。

## 立项与验证

需求记录及三个参照的能力、查阅位置和差距见 [调研与来源](SOURCES.md)。总体承诺是恢复每个值、每格说明来源、结果可独立复核。项目选择 Python 文件入口，方便导入现有离线清洗流程。输入处理和导出在 [unfold.py](unfold.py)，端到端验证在 [tests/test_cli.py](tests/test_cli.py)。

| 阶段 | 目标与实际变化 | 验收与证据 | 当时剩余问题 |
|---|---|---|---|
| V0 | 用已有解析器读取含显式零、显式首值、缺值和尾部全默认行的输入。回读密集结果时第 1、3 行相同，稀疏字典仍能分辨来源 | `python3 -B evidence/reference_probe.py`，实测六种读取模式。[原始输出](evidence/v0-reference.txt) | 需要在读取阶段保留来源，也需为含字面问号的 CSV 约定缺值标记 |
| V1 | 完成 CLI、逐格来源、可防碰撞的缺值标记、按列计数、验证后发布 | 8 个测试通过，含真实 8×6 单元格回译和无效输入；两个演示共 68 格完成逐格来源/计数反查。[测试输出](evidence/v1-tests.txt) · [反查输出](evidence/v1-roundtrip.txt) | 尚未测量极宽表的写盘成本；此处证据覆盖本页列出的格式子集 |

公开样本运行命令为 `python3 -B unfold.py examples/lenses.arff result-lenses`。第一条记录仅写出索引 0 的 ID，CSV 会依据各列声明补齐五项标签，逐项恢复成 UCI 的原始编码为 `1 1 1 1 1 3`。其余 7 行均由测试对照原始记录。完整测试及已生成示范的复核只依赖标准库。V0 参考脚本另外需要 scikit-learn 1.8.0 自带的 liac-arff 2.4.0。

## 交接时复核任意一包（V2）

```sh
python3 -B verify.py examples/lenses.arff demo/lenses
python3 -B evidence/handoff_case.py
```

将命令中的两处路径换成手边的原 ARFF 和交接包。核对程序按 ARFF 的声明及实际行顺序重新解释输入，逐格比对两张 CSV 的表头、列宽、显式数值拼写、标签、缺值标记与来源，再复核整份 JSON，包括枚举顺序、默认值、行统计及每列的六项计数。成功退出 0；首处差异或文件缺失、损坏退出 2，输入和包都保持原样。按报告中的 ARFF 物理行和数据行（从 1 起计）及列名回查。交接需要更正时，从确认过的原件导出到**新目录**，再核对新包。

独立评审 R1 给出的误改情境已复现：在复制的站点包中把第 4 行 visits 的显式值 8 改为 88，V1 示例检查仍退出 0；V2 准确报出 ARFF 第 11 行、data.csv 数据行 4、列 3 的差异。测试覆盖只读性、计数、字典类型、来源、文件缺失、截断、额外行和损坏 CSV。核对和导出共用 ARFF 解析器，格式解释的正确性另由 V0 外部读法和 UCI 原始编码夹具验证。[复现输出](evidence/v2-before-after.txt) · [14 项测试](evidence/v2-tests.txt) · [V2 核心摘要](evidence/v2-core.sha256)
