# 角规样地测树汇算 · Prism Tally

林业调查员可把同一林分的**已调查样点清单**和**逐木记录**导入本地，按样点使用的断面积系数（BAF）汇算 ft²/ac 和株/ac。遇到有争议的树，可凭点号和树号调出原始行、坡距校正、临界半径、入样权重和这株树对林分均值的贡献。

## 五分钟复核一株边界木

需要 Python 3.9 或更新版本，使用标准库。所有命令在本项目根目录运行。

```sh
python3 -B tally.py run examples/points.csv examples/trees.csv --boundary half --output my-stand.json
python3 -B tally.py trace my-stand.json R01 02
```

训练卡有三个已调查的样点，R03 未记录到任何树。第一条命令输出 **18.333 ft²/ac，33.041 株/ac**，并将完整精度的复核表写入指定 JSON。第二条命令读取该报告，查到 R01 的 02 号栎树。原卡记为胸径 10 in，坡距 34.375 ft，坡度 75%。换成水平距是 27.5 ft，刚好等于 BAF 10 对该树的临界半径。按 `half` 计，这株在本点贡献 5 ft²/ac 和 9.16732 株/ac，在三个点的林分均值中贡献 1.66667 ft²/ac 和 3.05577 株/ac。

再把政策换为 `in` 运行到另一个文件，林分断面积变为 20.000 ft²/ac。若漏录 R03，原政策下结果会上浮到 27.500 ft²/ac，高估 50%。[完整演示记录](evidence/demo.txt) · [可重开的训练卡报告](evidence/field.json) · [八种变动的实测表](evidence/scenarios.csv)

## 导入自己的卡片

两份文件均用带表头的 UTF-8 CSV，可以由电子表格导出。列可重排，表头拼写须一致。标识符按文本读取，前导零有意义。数值采用十进制定点数，整数和小数部分各最多 12 位。

| 文件 | 列 | 填写方法 |
|---|---|---|
| 样点 | `point,baf_ft2_ac` | 每个已经调查的点一行，点号唯一，BAF 为正值，单位 ft²/ac。已调查零株点同样登记，尚未访问的点留在待访清单。 |
| 样木 | `point,tree,species,dbh_in,basis,distance_ft,slope_pct` | 每株一行，树号在各点内唯一。树种按填写文字原样分组。胸径为正值，单位 in。 |
| 量测边界木 | `horizontal` | `distance_ft` 填样点中心到树干中心的水平距离，单位 ft，坡度留空。 |
| 量测边界木 | `slope` | 填坡距 ft，以及同一条量测线升降量/水平距离 × 100 的有符号坡度百分数。例如 75 表示 75%，上坡、下坡均可。 |
| 清楚的目视判定 | `prism-in`、`prism-out` | 采用现场角规明确的取舍。距离与坡度两栏留空，报告保存原始判定依据。模糊的目视判定应补测。 |

`--boundary` 每次必填。对由原始量测数值算出的严格相等，`half`、`in`、`out` 分别给 0.5、1、0 权重。量测误差范围或“看起来接近”应按调查规程在现场复测。所有树种共用同一个样点分母。可在已存在的目录内指定输出路径。有效导入将原子替换该文件。拒绝重复记录、未知点号、缺坡度、不相容字段、非正胸径与 BAF 等输入，并在标准错误中标出文件与行号或表头，不完整导入会保留前次报告。

## 如何复算

记胸径为 D（in），每株的树干断面积 g = π(D/24)²（ft²）。入样面积为 g/BAF（ac），乘 43,560 转为 ft²，从圆面积反求临界半径 R = D√(43,560/(576 × BAF))（ft）。坡距 L 和坡度百分数 S 对应的水平距 H = L/√(1+(S/100)²)。程序用原始十进制有理数直接比较 R² 与 H²，最后才对显示数值开方，避免因四舍五入而误判边界。报告中正的 `margin_ft` 表示在临界圆内。

每株未加权展开系数是 BAF/g。按入样权重 w，该株对样点的贡献为 w × BAF 和 w × BAF/g。求和后除以已调查点数得到林分均值。报告的 `trees` 保存每株的原字段、CSV 行号及两级贡献，`points` 保存每点的 BAF、实录数、加权株数与估计，`species` 给各树种在**整个林分**的每英亩均值，`stand` 给全林分值及零株点数。`sources` 记录两份输入的文件名和 SHA-256，可用于匹配归档原卡。JSON 保留浮点计算精度，终端表格作显示舍入。

本工具适用同一林分的等权样点。点位布设、现场漏测、林分边缘校正、信赖区间与分层权重需另行处理。输入的距离到树干中心，胸径和距离需在导入前统一为上述英制单位。

## 用公开资料和实际改动复验

```sh
python3 -B v0/probe.py
python3 -B tally.py run examples/clemson_points.csv examples/clemson_trees.csv --boundary half --output my-clemson.json
python3 -B evidence/compare.py
python3 -B -m unittest discover -s tests -v
```

Alabama 八点公开练习列出每点计数，结果为 720/8 = **90 ft²/ac**。其原表没有逐木胸径和距离，因此只据此校验断面积。V1 测试将原计数展开为明确标注的测试行。另附 Clemson 表 3 原始五株树种、胸径和现场入样记录，无需补造距离，可直接算得 **50 ft²/ac，102.894 株/ac**。[参照逐项核对](REFERENCES.md) · [公开调查卡报告](evidence/clemson.json) · [首轮探针](evidence/v0.txt) · [版本与遗留项](VERSIONS.md)

## 收到归档报告后核账

```sh
python3 -B tally.py verify evidence/field.json
python3 -B tally.py trace evidence/field.json R01 02
python3 -B -m unittest discover -s tests -p 'test_archive.py' -v
```

重开时从内嵌的样点、BAF、树卡原始字段和政策重新判定全部树，逐字段核对每株展开、逐点、树种以及林分合计。任一处出现计量冲突，命令退出 2，指出字段及保存值和复算值。原卡文件可离线存放。原文件指纹可另行对照，报告内部一致性检查无法鉴别所有原始字段与其结果一起被重写的情况。新报告以文本保留原始 BAF 精度。早期 `prism-tally/1` 报告从归档数字恢复 BAF；极高精度 BAF 若早已被舍入，需要用原 CSV 重新导入。[初评问题](reviews/practice-v1.md) · [修前重现](evidence/v2-before.txt) · [修后重验](evidence/v2-after.txt)

## 按断面积影响安排复测

```sh
python3 -B tally.py sensitivity evidence/field.json --horizontal-error-ft 0.1 --output my-remeasurement.json
python3 -B -m unittest discover -s tests -p 'test_sensitivity.py' -v
```

输入一个足以覆盖卷尺或水平投影误差的半宽，单位为**水平英尺**，例如 0.1。程序先核账，再让每株量测木的真实水平距在 [max(0, H−0.1), H+0.1] 内变化。它用本次归档政策决定端点恰好触界时的权重。同一张训练卡的结果如下。

| 距离情景 | 断面积 ft²/ac | 株/ac |
|---|---:|---:|
| 全部量测距离移到最远端 | 15.000 | 26.929 |
| 原卡 | 18.333 | 33.041 |
| 全部量测距离移到最近端 | 20.000 | 36.096 |

四株量测木中只有两株可能改判。优先复测 R01/02，其入样变化能使林分断面积摆动 3.3333 ft²/ac。其次是 R01/01，其最远端恰好触界，半株到整株的影响为 1.6667 ft²/ac。归档 JSON 同时给出原始行号、当前余量（ft）、远近端权重、林分断面积与株数的摆幅。相同断面积影响时，按株数影响从大到小排序。携带清单回现场补测，再更新原卡重新运行 `run`。

该区间回答指定距离误差下的最坏情况，假设胸径、BAF、样点位置和不同点的权重固定，目测取舍保持原状。坡距先按原坡度折算成水平距，然后施加误差。参数需要按仪器与现场协议确定；本例的 0.1 ft 用于演示。抽样方差、测量误差概率和漏木风险需要额外资料。把参数设为 0 可复验原估计。[终端展示](evidence/v3-distance.txt) · [可重开复测清单](evidence/distance-01.json) · [端点与零误差测试](evidence/v3-tests.txt)
