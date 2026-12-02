# Ratio Foundry · 有限库存齿轮合成

把齿轮盒里的**齿数和实物份数**交给搜索器，找出外啮合串联复合轮系。每加一级需要两件齿轮。结果告诉你在给定库存下，多用一级能把理论减速比的误差降到多少，并给出可以逐项清点的配置。

## 从一盒齿轮开始

需要 Python 3.10+，使用标准库，无安装和联网步骤。在项目目录运行：

```sh
python3 ratio_foundry.py examples/catalog-3938.json
python3 ratio_foundry.py examples/workshop-deep.json
python3 ratio_foundry.py examples/catalog-3938.json --format json > /tmp/ratio-catalog.json
python3 ratio_foundry.py examples/catalog-3938.json --format csv > /tmp/ratio-catalog.csv
python3 -B -m unittest discover -s tests -v
```

示例使用有 13 件实物的 3938 挂轮套装。目标减速比为 127/100。单级 45→57 给出 19/15，相对误差 1/381；两级 35→40、45→50 得到 80/63，误差缩到 1/8001。三级没有进一步改善。原始输出可直接查阅。[文本](evidence/catalog.txt) · [精确 JSON](evidence/catalog.json) · [工作表 CSV](evidence/catalog.csv)

| 我想检查 | 输入 | 预期 |
|---|---|---|
| 双份同规格是否都可用 | [20→80 两次](examples/normal-turning.json) | 两级准确减速 16，输出同向 |
| 加速时分子分母和方向 | [已发表的转速习题](examples/ryan-speedup.json) | 减速比 1/12，30 rpm 输入得到同向 360 rpm |
| 很接近但无法精确实现 | [恒星时齿组](examples/sidereal.json) | 4029/4018，误差 4411/20145004411 |
| 齿数满足，方向不可行 | [一对齿轮要求同向](examples/impossible-direction.json) | infeasible，无候选 |
| 比较真实库存下的级数 | [3938 套装](examples/catalog-3938.json) | 三级数据，两个 Pareto 档位 |

## 输入与取舍

复制任一示例，或从标准输入传入一项任务：

```sh
echo '{"stock":{"18":2,"36":1,"54":1},"target":"6","direction":"same","max_stages":2}' | python3 ratio_foundry.py -
```

- `stock` 的键为无前导零的正齿数，值是正整数份数。双份 40 齿可同时担任主动和从动。数量为零的规格直接省略。
- 目标 `target` 表示绝对的 **输入转速/输出转速**。允许正整数、带引号的十进制或分数（例如 `"0.125"`、`"1/8"`）。小于 1 代表加速。整数运算贯穿搜索与排序。
- `min_stages`、`max_stages` 默认为 1 和 3，支持 1 至 8。每次外啮合反转方向；`direction` 可取 `same`、`opposite` 或默认的 `either`，参照输入轴。
- 报告仅显示两个目标（级数少、误差小）均不能被已有方案改善的档位。JSON 与 CSV 也包含被支配的最优级别。 `--keep N` 为每一并列最佳比值保留至多 N 个物料配置；并列总数仍完整计数。CSV 一行对应一个证据配置，`pairs`、`used` 为可解析的 JSON。不可行时 CSV 留一行状态。
- 可选 `tolerance` 使用与目标相同的精确数字格式并允许零。`first_acceptable_stages` 是满足相对误差上限的最短可行级数；没有满足条件的轮系时，JSON 返回 `null`。文本与 CSV 也记录结果。
- 命令返回 0 表示完整搜索（包括无解），2 表示输入错误，3 表示超出 `--budget` 工作量。默认两百万次搜索访问，预算超限时不会输出半成品。调高预算或减小题目可重跑。
- 若 `direction=either`，相反方向也能参与档位之间的支配比较。需要相同输出方向时显式指定方向再比较。

## 算法与验证

对于第 i 次外啮合，主动 aᵢ、从动 bᵢ。它们分别位于相邻轴；该从动轮和下一级主动轮同轴刚接。减速幅值 R=∏bᵢ/∏aᵢ，带符号输出/输入为 (−1)ˢ/R。相对误差 e=|R−T|/T；比较时用整数交叉相乘避免接近比值被浮点合并。

固定级数 s，建立所有 s 件有界齿轮多重集的乘积索引。对每组主动轮，从目标乘积两侧分别向外查找仍符合库存约束的从动轮。一侧的误差一旦严格超过当前最优，就可以跳过该侧余下的乘积。等误差不剪枝，因此保留所有并列解。各级全部合法配置的数量单独计算，依次把每种齿轮的可用份数分给主动侧、从动侧或留存。任一合法轮系都映射到其中一对多重集；反过来，两边各按齿数升序配对即可构造合法的运动学见证。重新分配各级配对或改变级序仍得同一端点比值，因此把这些轮系视为等价。两个不同的物料分配即使乘积相同，也分别计数。 `allocations` 为经过上述等价合并后的可行分配数。`best_ratios` 给出同一误差下各比值的分配数。高速轴、中间转速或齿距若受限，则这种等价关系不再充分。

每个 s 先取全局最小 e；从低到高级保留严格刷新最小误差的档位，误差相同则较短方案支配较长方案。测试中的另一套算法给每个齿轮实物编号，穷举有序槽位的所有不同实物排列，再计算误差、去重、逐对检查支配关系。它与主算法比较 36 个固定或种子可复现的库存题目，亦核验每个输出见证的库存及带符号比值。[穷举核对](tests/test_oracle.py) · [命令行、重开导出与外部算例](tests/test_cli.py)

[五级工作盒实例](examples/workshop-deep.json) 允许 16 件互异齿轮组成一至五级，每级均有可查的最优方案。3,090,236 个合法分配中，五级首次达到相对误差 1/4000；两个物料见证见[实测结果](evidence/workshop.txt)。

范围限于理想外啮合、刚性同轴复合的比值筛选。安装空间、中心距、模数、轴径、干涉、载荷、效率或安全裕度需要另行分析。工具没有进行 CAD、制造或实机试验。

[直接需求证据、三个参照、数据来源与差距](docs/references.md) · [版本与实测](docs/stages.md) · [项目登记](project.json)

[独立评审、问题与复验](docs/reviews/README.md)
