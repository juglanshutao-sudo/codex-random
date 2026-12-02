# 先修课排程册 · Dependency Docket

给学生和顾问一起核对一份有限的待修课清单。输入已修课程、必须先修的课程、周期性开课学期，以及每学期可承担的学分与门数。命令行给出最早完成学期、每期课程组合与可重开的证书。期末才算修完先修课。一个学期的等待也计入总时长。

## 从气象课程表开始

Python 3.10+，仅需标准库。在本项目目录执行以下两条命令。

```sh
python3 docket.py solve examples/meteorology.json -o plan.json
python3 docket.py verify examples/meteorology.json plan.json
```

示例从偶数年秋季开始，使用 Iowa State 2025–26 目录中 12 门气象课的学分、典型开放学期和先修链。示范学生已修 MATH 1660、PHYS 2320、MATH 2660，每学期为这些课程留出 7 学分、最多 2 门，暑期跳过。数学或物理的“已修或同修”由这份假设成绩单满足。奇数年春季才开的 3600 和偶数年春季才开的 4070 共享四期循环。最早在第 8 学期完成，实际选课前需确认当年开放情况。完整输出可与 [保存的排期](evidence/meteorology-proof.json) 对照。学校未为本项目提供个人成绩或排期验证。

## 哪一门可以往后移

```sh
python3 docket.py solve examples/meteorology.json --alternatives -o choices.json
python3 docket.py verify examples/meteorology.json choices.json
python3 -B evidence/catalog_oracle.py
```

容量相同，顾问可能需要为一门课、实习或转学时间让出空间。使用 `--alternatives` 后，示例中的 580 份八学期计划都计入统计。MTEOR 4070 在每个最短方案中都于第 8 期修读；MTEOR 3600 则可选第 2 或第 6 期。逐课清单给出每一门所有可行的期号，允许中间出现空档。不同课程的期号可能互相排斥，逐期 `schedule` 给出一份完整的相容组合。代表方案优先把较多学分放在前期，同学分时优先较多门数，然后按课程标识稳定选择。同一学期内课程的排列视为同一个方案。[完整备选结果](evidence/meteorology-options.json)

备选分析保存每一个首次抵达状态的同深度前驱。在最短完整方案中，每个前缀自身也最短；若可以更短到达同一状态，就能接上原后缀更早修完。从最早的毕业状态反推，只保留能通往该状态的最短前缀。每条相关边上的课程可在该学期修读；把所有后继的完整后缀数相加得到该状态的方案数。该模式的预算消耗通常比只求一份证书大。

## 自己编排课程

复制 `examples/greedy.json` 并修改。以下课程计划首期为 Fall，Spring 后重复。每门列出的课都须修完一次，`completed` 中的标识代表已修课程，可包括课表之外的先修课。名字大小写敏感。`offered` 空数组表示整个周期都不开课。每期可省略 `max_courses`，此时仅受学分限制。学分和上限使用同一整数单位，半学分可将所有值统一乘二。课程组指同学期可修的一组课程，当前输入支持同时满足全部列出先修课的条件。

```json
{
  "calendar": [{"name":"Fall","credits":4},{"name":"Spring","credits":4}],
  "completed": [],
  "courses": [
    {"id":"A","credits":2,"offered":["Fall","Spring"]},
    {"id":"B","credits":3,"offered":["Fall"]},
    {"id":"C","credits":2,"offered":["Spring"],"requires":["B"]}
  ]
}
```

在 Fall 先选 B，Spring 同修 A、C，两期完成。若先选 A，将错过只在 Fall 开设的 B，至少延长至第四期。若须比较不同的入学季，旋转 calendar 数组，同步保留课程引用的阶段名，再求解。所有开放期和容量无限周期重复，结果适用于这组机构与个人假设。

| 命令结果 | 含义 | 退出码 |
| --- | --- | --- |
| optimal / verified | 最短排期或已验证的证书 | 0 |
| infeasible | 先修环、从不开课、可开期都容不下一门课；附课程和原因 | 1 |
| 输入错误 | JSON、名称、证书或文件有错误，详情见标准错误 | 2 |
| limit | 已达到候选组合预算，尚待确定 | 3 |

```sh
python3 docket.py solve examples/cycle.json
python3 docket.py solve examples/closed.json
python3 docket.py solve examples/meteorology.json --budget 1
python3 -B test_docket.py
```

默认预算为 500,000 次候选组合检查，可使用 `--budget N` 调整；证书检查同样受此参数控制。输出默认写入标准输出，`-o` 原子替换指定文件。目录指纹使用排序对象键后的 UTF-8 JSON；数组顺序和元数据也是指纹的一部分。

## 凭什么是最短学制

结点由已修集合和下一个开课阶段构成。每条边表示过一学期，枚举满足当前学分与门数的所有课程子集，含空集。先修判定使用学期开始时的已修集合。广度优先首次到达同一结点时深度最小，两条到达该结点的路径今后的可选课完全相同，故可合并。父指针重建逐学期见证。首次在下一层生成全课程集合时得到最短时长。至多有 P × 2ⁿ 个结点，P 是周期长度，n 是待修课数；可选课程多时，枚举组合也有指数成本。

对无限重复且只含上述条件的日历，无先修环、每门课至少能单独在一个开课期修读，即可按拓扑顺序逐门等待开课，至多 P × n 学期。因此三类阻塞原因覆盖模型中的全部无解情形。`verify` 重读原始约束，逐期验算先修、阶段、学分、门数及覆盖率，再重跑最优搜索核对长度；同长的其他合法排期也能通过。测试中的另一算法给每门课直接指定学期并遍历赋值，无需复用求解器的图或课程组合生成器。

## 参照与用途

以下资料均已实际打开和阅读。引用公开规则与数值字段，示例采用重新整理的 JSON，代码和合成场景为原创。

- University of Washington 注册处列出学生从下学期直到毕业的制订计划、比较课表和与顾问分享的工作流。本工具选择可离线交流的排期证书。正式学位审计、余位和注册须在相应院校系统办理。[Registration Resources](https://registrar.washington.edu/register/resources/)
- Iowa State 历史目录的 3010→3410→4430→4070 链同时体现先修、学分与单双年开课。示例只取所列课程的目录事实，起始季和课程容量为个人情境假设。真实院校的替代先修、许可、临时停开、具体教学班等需要单独确认。[Meteorology, 2025–26 Catalog](https://catalog.iastate.edu/previouscatalogs/2025-2026/azcourses/mteor/)
- CSPLib 030 以先修、每期学分和门数描述课程负担，原问题在给定期间内求平衡。本工具使用课程负担的双重约束，把目标改为周期目录中的最早完成期。[Balanced Academic Curriculum Problem](https://www.csplib.org/Problems/prob030/)
- Stanford CS221 的课程排程作业以历史已修、学期和先修约束表达个人课程请求，还允许替代课和权重。本项目采纳已修与先修的区别，集中验证固定必修清单的最短性。[Course Scheduling](https://stanford-cs221.github.io/autumn2024/assignments/scheduling/index.html)

## 版本与证据

| 轮次 | 改进目标与实现 | 实测与剩余差距 |
| --- | --- | --- |
| V0 | 用逐课枚举检验“按名称尽快选课”是否总能最早完成。 | [原始输出](evidence/v0.txt) 显示 64 组指派中存在 2 期安排，贪心需 4 期。随后加入通用课程图与重建。 |
| V1 | 实现周期图搜索、完整证书、三种无解诊断、双重上限和预算退出。 | [真实目录证书](evidence/meteorology-proof.json) 重开后确认为 8 期；180 组固定种子独立小图穷举核对、CLI 往返、延长排期篡改及格式检查通过。[测试输出](evidence/v1-tests.txt) 与 [源码摘要](evidence/v1.sha256)。当时交由独立评审定位风险，V3 补齐多解解释。 |
| V2 | 独立评审发现 Python 会把布尔值与同值整数视作相等。改为严格比较无解证据的 JSON 类型，并检查证书根字段。 | [修正前实跑](evidence/v2-before.txt) 中 3 份篡改证书被误判通过。新测试覆盖外层学分、相同浮点数、嵌套容量和门数，全部拒绝；[V2 测试](evidence/v2-tests.txt)。随后处理多解选学期的顾问需求。 |
| V3 | 从只输出单一排期扩展到统计全部最短排期与逐课可行期号，用最短路径的所有前驱反推。 | 独立按课程直接赋值：7 期无解、8 期恰好 580 份方案，12 门课的可行期号逐项吻合；[目录复核](evidence/v3-catalog-oracle.txt)、[回归](evidence/v3-tests.txt)、[原始文件摘要](evidence/v3.sha256)。仍受课程组合搜索的指数规模制约。 |

独立评审从最后一个学期逆向排课，复现七学期 0 份、八学期 580 份，核对 12 门课的可修期号，并从 CLI 复验 V1 的三种证书篡改在 V3 被拒绝。[独立复验报告](../_lab/batches/20261201-f9ea0616/reviews/P11-review.md)

项目号 20261201-f9ea0616-P11，类别 G，负责账号 /root/p11，目录 dependency-docket--f9ea--p11。该算法适合为小规模待修清单作精确比对。先修解释、未来可开期和可承担的工作量是由使用者确认的输入。
