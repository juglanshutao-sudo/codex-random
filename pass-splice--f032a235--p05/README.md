# Pass Splice · 测井多趟拼接

把同一口井的主测、补测或复测 LAS 2.0 组合成一张测深递增表。每条曲线可以指定不同的趟次顺序。解释人员看到一个异常值时，可以在来源表中查到原文件、物理行号、同名曲线序号、原测深、单位换算后的值及竞争读数。

## 五分钟复现

Python 3.10+，运行只依赖标准库。本项目在 Python 3.12.14 上验证。进入本目录，在终端运行以下命令；输出目录使用新路径。

```sh
python -B splice.py inspect examples/forge/main.las
python -B splice.py merge examples/forge/plan.json ./forge-result
head -4 forge-result/depth.csv
python -B -m unittest discover -s tests -v
```

```text
12 depths [M] · 3 channels · {'conflict': 18, 'fallback': 2, 'no_source': 12}
depth,gamma,caliper,crossplot_porosity
975.2076,233.0148,282.95346,
975.36,224.3993,284.75432,
975.5124,222.7998,284.75432,
```

第三个测深对应 3200.5 ft。主测伽马为 222.7998 GAPI，复测为 228.3822 GAPI，清单选定主测。井径优先用复测，11.2108 in 换为 284.75432 mm。两趟 PHIX 在该处均记录空值，结果留空。[实际深度表](evidence/forge/depth.csv) · [逐值来源](evidence/forge/sources.csv) · [事件](evidence/forge/issues.csv) · [归档源行](examples/forge/origin.csv)

## 处理自己的趟次

1. 对每个 LAS 运行 `inspect`，核对井名、井标识、测深基准、深度单位及曲线名与序号。约定第一通道表示测深。提供多个强标识时核对同类型的 API 和 UWI。
2. 复制 [清单](examples/forge/plan.json)，设置 `well`、`datum`、`depth_unit`，用 `sources` 将自定的趟次 ID 关联到相对于清单的文件。程序检查每个 WELL、已有的 LMF。缺失 LMF 时，需要在对应 source 内写明 `datum_evidence` 的人工核对依据，例如有页码的测井报告；已有的冲突基准始终报错。
3. 在 `channels` 里声明输出名、单位和 `priority` 候选序列。每一项指定 `source` 和 `curve`；有重名时添加整数 `occurrence`（从 1 起）。先检查高优先级的非空读数，遇到空值或完全没有该深度时继续往后查。输入清单里的通道次序决定 CSV 列序。
4. 运行 `merge PLAN NEW_DIR`。打开 `depth.csv`、`sources.csv` 和 `issues.csv`。归档 `manifest.json` 连同源 LAS 与原清单。现有目录会被保留，重跑请使用新目录。

默认使用**全部实际测点的并集**，以有理数换算深度后判断相等。需要已知测量网格时，在清单根对象中加入下例；三个十进制字符串均使用目标深度单位。

```json
"grid": {"origin": "0", "step": "0.3048", "tolerance": "0.0001"}
```

所有测点必须各自命中唯一网格点，且一趟内两个测点不能落入同一格。一个都没命中或有多个可能位置时，错误会指到文件 ID 和位置。网格仅用于匹配已有测量，没有采样的格点不写入表。

## 怎样读证据

| 文件 | 用法 |
| --- | --- |
| depth.csv | 深度、各目标曲线数值；空串表示没有有效来源。列单位见 manifest。 |
| sources.csv | 每个深度和目标列按优先级列出所有候选。`selected` 入选，`alternate` 有效但优先级较低，`null` 原文件空值，`absent` 该趟没有测点。列号按 LAS 的 ~C 顺序从 1 起。行号或行段从文件第一行起算，适用于 WRAP 记录。 |
| issues.csv | `conflict` 表示多个有效读数换算后不完全相同，`fallback` 表示取了次优候选，`no_source` 表示所有候选缺测。同一单元格可有多项事件。精确差异不代表仪器超差。 |
| manifest.json | 已用文件的 SHA-256、NULL、记录数、映射顺序、目标单位、井名与基准、网格和事件计数。 |

支持 UTF-8 或 Latin-1 数值 LAS 2.0、空格分隔、WRAP YES/NO、正反测深、变步长（STEP=0）。检查 STRT/STOP、非零 STEP、严格单调性、数值宽度与 WRAP 记录完整性。定步长有采样缺口时，请取回准确的文件头或经核实改声明为变步长，并另存订正依据。保留字段可采用十进制科学计数。暂不识别 TIME、任意日期、供应商自定义空值规则和带单位的数据单元。

深度目标单位为 M 或 FT（F 等价）。曲线换算支持米、英尺、英寸、厘米、毫米；V/mV；API/GAPI；V/V、CFCF 和百分数。其他明确且相同的单位原值通过。CPS 到 GAPI 要有独立仪器标定，程序会拒绝这种映射。十进制无法精确表示的结果写最简分数，例如 1 m 为 1250/381 ft，数值软件应按分数载入。计算在内存中进行。

## 样本与验证

- [真实数据与归属](examples/forge/NOTICE.md)含来源许可、原档重建命令和加工说明。两趟在整个训练节选内拥有真实可见的重复测量。
- [人工边界清单](examples/hand/plan.json) 覆盖倒序英尺、正序米、重复 GR 与趟次空值。运行 `python -B splice.py merge examples/hand/plan.json ./hand-result`，三行按米排序为 30、200、10，中间回退至 down。[手算样例实跑](evidence/hand/depth.csv)
- 无依赖回归用例实际覆盖输入订正重跑、歧义、边界吸附和字节级重现。可选的单文件解析对照用 `python -m pip install lasio==0.32`、`python -B tools/compare_lasio.py` 运行。[103 个单元格的结果](evidence/lasio.txt)
- [立项、参照与方法边界](docs/scope.md) · [迭代证据](docs/iterations.md) · [源码许可证](LICENSE)
