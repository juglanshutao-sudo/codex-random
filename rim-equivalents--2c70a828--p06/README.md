# 陶缘器量账 · Rim Equivalents

供田野清点和馆藏陶片复核的离线命令行工具。输入出土单元、胎质、逐片口沿读数和接合证据，导出分组当量、可量覆盖率、最大器数估计及跨单元清单。只需 Python 3.8+ 标准库。

## 用两袋陶片做一次复核

在项目目录运行，下列输出路径须尚未存在。

```sh
python3 rim.py examples/training out-training
python3 rim.py examples/claverham out-claverham --by fabric,form
python3 evidence/check_claverham.py
python3 -B -m unittest discover -v -s tests
```

教学登记中，101 单元的两片口缘分别为 25% 和 35%，接合后仍各自贡献有区别的弧段。该单元 EVE 为 0.60，最大器数为 1。102 单元有同器第三片，口沿变形无法量读，因而该层 EVE 留空。打开 `out-training/cross-context.csv` 找到 T01、T02、T03，再查 `joins.csv` 的 J01、J02 两条依据。103 单元保留实测登记为零的口片。104 只有底片，覆盖率无分母。

第二个命令使用有许可的英格兰 Claverham 发掘记录。七条单片实测记录给出 0.39 EVE；其余两条多片合记的数值由独立核对脚本保留，共九条还原报告的 0.92。实物记录没有提供接合证据，示例接合表为空。参见[资料来源与方法对照](SOURCES.md)。

## 录入自己的材料

复制 `examples/training` 的两份 CSV，保留表头。可以用文本编辑器或电子表格编辑 UTF-8 CSV。编号和出土单元均作文本处理，保留前导零。每行是一件独立登记的出土陶片。新断片先按项目规程重组成原登记片。多个实物已合并的考古登记批次应保留在原台账，另作汇总核对。

| sherds.csv 字段 | 填写规则 |
|---|---|
| id、context、fabric | 唯一片号、原出土单元、胎质代码。未知胎质使用项目已约定的标识 |
| form | 可空，项目器形标签。如果按 form 分组，空值单列 |
| part | rim、body、base、handle 或 other；一片含口沿时登记为 rim |
| rim_percent | 原记录所量整圈百分比 0–100，允许至四位小数。25% 填 25。未量留空；数值 0 仅用于原记录明确给出零。非口片必须留空 |
| source | 可回查的登记簿、实物编号或测量出处 |

`joins.csv` 使用 `left,right,status,evidence` 表头。每对片号保留一个现行判断。`confirmed` 为分析员确认同器的证据，`possible` 标待复查，`different` 为明确异器。每条均须提供出处或观察描述。学生示例含实物断面吻合、仅颜色相似以及截面排异三种不同证据。空清单保留表头。

以逐片数据为基础，每件实物只登记一次。重新测量应改正对应片号；整组重测不能和成员逐片读数相加。同一实物误用多个片号、某段口弧重复描绘而总和仍不足 100%，须由记录人据原物清查。曲率不规则或残存不足以可靠套图时可保留口缘记录、读数留空。

## 计数口径

- **EVE** 等于组内实测口沿百分比之和除以 100。未知片不贡献分子并保留于未量数；整组没有读数时 EVE 留空。多器总和可以超过 1。已证实同器组超过 100% 时会报错，提示重查接合或量读。一个器有多个独立口部时应另行建立测量口径。
- **覆盖率** 等于实测口片数除以全部口片数。展示到小数点后两位，同时输出分子和分母。非口片单列。
- **最大器数** 是全登记范围先按已确认同器关系作传递合并，再数每个分组中出现的不同接合分量。尚无同器证据的孤片和非口片各保留一个可能个体。跨组分量可同时出现在多个局部计数中，全体器数从全图重新计数。例中各层上限合计 5，整批上限 4。MNV（最小器数）需要独立判断，留给项目分析员。
- 跨层接合保留每片原始出土单元。不同胎质的已确认同器组会在 `fabric_review` 标 1。异器判断与传递接合矛盾时整次运行退出。可能接合不参与并查。

## 交付与重算

| 文件 | 查阅内容 |
|---|---|
| groups.csv | 指定分组的片数、覆盖率、口沿分子与 EVE、最大器数 |
| sherds.csv | 原始字段、测量状态和所属接合分量 |
| joins.csv | 全部关系、证据和是否直接跨单元 |
| components.csv、cross-context.csv | 全部分量及跨单元子集，含成员、原单元、胎质与 EVE。编号取字典序最小片号 |
| report.json | 全登记范围总数、方法说明、分组字段及两份输入的 SHA-256 |

默认按 context,fabric 分组；可用 `--by context` 或 `--by context,fabric,form` 等组合。先校验全量，再发布一整份新目录。错误会返回退出码 2；修正原表后重跑。已有输出可重新打开并单独查阅；另选目录可比较两轮结果，核对原表哈希。可在 [evidence](evidence) 查看已经实际跑出的教学和发掘样例。

[阶段记录](STAGES.md) · [研究、取材与权利](SOURCES.md)

任何登记目录都可添加 UTF-8 `scope.txt`，写明取样范围、筛选条件、母体和来源；工具把原文嵌入 report.json 的 sample_scope 并记录文件哈希。Claverham 的 7/7 仅代表按正读数且单片筛选的七行。完整档案中两时期共有 51 片、1153 g，同期发表文字给出 48 片、1116 g；两处均为 0.92 EVE。[原表与四级分母](SOURCES.md#原表报告与筛选分母)

## 哪个接合导致局部器数不能相加？

打开 `component-groups.csv`，按 `groups_touched > 1` 找到跨越本次分组边界的接合分量。每行给出此组成员、局部 EVE、未量口片和穿过这组边界的已确认接合片号对。用这对片号在 `joins.csv` 查原始证据。分量跨三组时会在三行出现，对局部上限和贡献两个重复出现。report.json 的 grouping_audit 提供局部上限之和、全局上限及其差值。

```sh
python3 rim.py examples/training out-context --by context
python3 rim.py examples/training out-form --by form
```

按出土单元，T01 分量跨两组，直接边 T02–T03 见 J02；101 的 0.60 EVE 和 102 的缺测分别留在原组。按器形，三件成员同属 jar，局部计数合计由 5 变为 4，全档计数始终为 4。[按单元查重](evidence/v3/training/component-groups.csv) · [按器形查重](evidence/v3/by-form/component-groups.csv)

[独立审查、修正与 V3 复验](reviews/README.md)
