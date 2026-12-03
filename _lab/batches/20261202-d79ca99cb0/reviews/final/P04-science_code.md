# P04 · B 最终方法与实现复验

冻结提交 `a85a4303a732997a87ec83274b98c4311bfe7030`，对照 V1 `97116dd09eede742da78bb6a97c09d23a8f444c8`。x86-64 Linux 6.18.64，Python 3.12.14。B04 已关闭，V3 覆盖率、参数错配与整条真值可行性检验通过。

```sh
python -BO -m unittest -v
python -BO experiment.py --out /tmp/p04-final
python -BO sensitivity.py --source /tmp/p04-final/trials.jsonl --out /tmp/p04-final
```

在开启优化的解释器内，13/13 项测试通过；将 solve 包装为返回每点空标签、保留其他真实字段，生成器在 seed 811 / dense / 0 / start 立即以 ValueError 报告覆盖失败。旧版会在同一注入下汇报 888 个真标签全覆盖。对正常输入，288 份记录、640 份枚举、1,080 个校准或布局案例、1,704 个参数网格边与 46,008 次逐点包含性检查均完成。重建的 trials.jsonl、summary.csv、checks.json、sensitivity.jsonl、sensitivity.csv、boundaries.json 六份文件逐字节一致。直接从逐点真标签与候选集合重计为 9,216/9,216。

独立核查 V3 的联合轨迹判定，用相同的含噪缺采读数重建每个设置的真实标签带与锚点；向前传播单个固定标签序列的可达区间，每步先扩展速度预算，再与下一观测带相交。此算法独立于作者对所有时刻上下端点进行两两比较的冲突判据。全部 1,080 条判断一致。567 条整条真标签可行，506 条记录拒绝，4 条整条真值被排除但没有错单标签，3 条记录包含错误的单标签。固定读数、改变声明的 V/e 与改变锚点位置在数据中可按 seed 和布局还原。复验未发现新增的主要实现或证据问题。
