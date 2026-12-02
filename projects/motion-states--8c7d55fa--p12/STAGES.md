# 版本证据

| 阶段 | 已进行的工作 | 可检查的产物 |
| --- | --- | --- |
| V0，核心可行性 | 先固定可反驳的比较目标并写 32 条路径的穷举测试。用对数域实现正反向递推、联合路径与成对转移计数。最大成对计数误差 8.9×10⁻¹⁶ | [冻结协议](PROTOCOL.md)、[独立枚举算法](tests/test_oracle.py)、[原始输出](evidence/v0-oracle.txt) |
| V1，端到端 | 从三班无标签电流拟合模型，用固定模型解码留出班次；导出后验与待核区，录入带来源标记的决定。第 4 点发生可回查的校正 | [运行输出](evidence/v1-console.txt)、[模型与逐次似然](evidence/demo/model.json)、[审核前摘要](evidence/demo/initial/summary.json)、[审核后摘要](evidence/demo/reviewed/summary.json) |
| V1，研究与反例 | 同训练预算独立拟合 iid 混合基线，在冻结的三个条件各跑 12 班；另把 UCI 原始总表按时间拆分。对照外部 hmmlearn 的独立实现 | [36 次对照](evidence/study/synthetic-trials.csv)、[真实留出日](evidence/study/steel-days.csv)、[外部数值对照](evidence/library-oracle.txt)、[输入校验值](evidence/study/manifest.json) |
| V2，独立审查 | 交由批次协调者安排三种职责的独立评审与复验 | 当前记录到作者提交阶段 |
| V3，作者深化 | V1 发现偏移时错误状态仍可取得高后验。新增独立参考班次、按长度计算整班秩概率、来源验证、模型一致性检查、无匹配长度处理；以 90 个新留出班次检查三个条件 | [追加设计](evidence/V3-design.md)、[逐班秩与警示](evidence/v3/screening.csv)、[原始控制台输出](evidence/v3-console.txt)、[回归测试](evidence/tests.txt) |

V3 的作者改进在独立评审前完成。单元测试和外部数值对照均为作者运行；独立评审意见由协调者另行记录。
