# 阶段与实测

## V0 · 跨单元能否一致计数

目标为在不同出土单元共享一件器物时保住分层 EVE 和整批器数上限。基线是假定每片均可属于不同器，约束为已确认同器关系。四个登记片有六对可能的接合边；对全部 64 张图，独立枚举 256 种片号至假设器物编号的指派，保留满足所有已知同器条件的分配。并查集得到的全体和各层分量数须等于这些分配的最大值，任一不一致即失败。

执行 `python3 evidence/probe.py`，原始输出保存为 [probe-result.json](evidence/probe-result.json)。64 张图及 3 个局部范围核对完成。这个探查只检验小图的计数语义，不验证考古人员判读一条断面的准确度。原输入给 25、35、未知、0，分别验证可量的总和与缺测/零分开。

## V1 · 从记录到复核交付

加入逐片和关系两表导入、表头与行号诊断、全局并查、不同器反证校验、局部归组、覆盖率、跨单元清单、原始出处和导出。跨组记录有原始单元及共同的分量号，保留不具备可靠测量的口缘。

在项目根执行 README 的四个命令，取得如下结果。

| 实测 | 观察 |
|---|---|
| 教学示例 | 101 两片、EVE 0.60、上限 1；102 一片未量，覆盖 0%；103 含零量口及一片腹，EVE 0；104 无口，覆盖留空；整批上限 4，跨层分量 1。[导出](evidence/training-v1/groups.csv) · [跨层清单](evidence/training-v1/cross-context.csv) |
| Claverham 开放数据 | 七个独立登记片计 0.39；原档九个口缘批次计 0.92，重现发掘报告公布值。[分组导出](evidence/claverham-v1/groups.csv) · [逐行核对结果](evidence/claverham-reconciliation.json) |
| 自动检查 | 8 项通过，含全图穷举、上限跨层不可相加、整批 EVE 可超 1、同器超 100% 报错、矛盾接合、未测与零、错误输入和已有导出保护。[原始运行日志](evidence/test-v1.txt) |

剩余边界：使用者须在实体清点时保证同一实物只有一个片号，并判断圆度是否足以量测。带团组实测的档案只有在能恢复逐片出处时才可进入接合台账。独立评审待进行。

## V2 · 从上游复现取样并限定导出分母

独立评审指出 V1 核对只从九行摘录开始，且脱离目录的导出缺乏取样说明。复现 V1 的 `archive_rows=9` 和无 sample_scope 的 report.json 后，从有许可的 57 行原档重建所有筛选和逐片映射，接受外部 CSV 参数。新增对 51/1153 与发表 48/1116 的口径核对，列出两条可对应差额的档案行，保留归类原因未明。导出嵌入用户的取样范围，项目元数据已补齐。

实测 `python3 evidence/check_claverham.py`、`python3 rim.py examples/claverham 新目录 --by fabric,form` 与 9 项回归。移去原档行会中止对照；导出重开可读到样本、整批、发表三组分母。[原始结果](evidence/v2/reconciliation.json) · [脱离项目也可读的导出](evidence/v2/claverham/report.json) · [测试记录](evidence/v2/tests.txt) · [版本哈希](evidence/v2/files.sha256)

## V3 · 顺着接合证据解释分组计数

V2 的跨单元清单按固定的 context 展示，仍需分析员手工解释任意 `--by` 组合的重复出现。V3 把每个分量投影到实际选择的分组，导出组内片号、可量/未知口缘、局部 EVE 与直接穿越边界的确认接合；给出局部上限相加与全局上限的差值。可能接合和异器判断均不构成跨组证据。领域解释及筛选边界沿用 V2。

实测 README 的按层、按器形命令及 Claverham 胎质/器形案例。按层出现 5 次、全局 4；按器形 4 次、全局 4；Claverham 7 次、全局 7。T02–T03 的跨层证据只在按层查询出现。[分组演示](evidence/v3/training/component-groups.csv) · [原始输出](evidence/v3/by-form/report.json) · [Claverham 导出](evidence/v3/claverham/report.json) · [10 项回归](evidence/v3/tests.txt)。现场取样与同器判定仍依赖记录人的观察，独立终验待进行。
