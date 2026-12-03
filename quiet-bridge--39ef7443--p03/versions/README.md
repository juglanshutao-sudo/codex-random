# 阶段记录

|阶段|可重跑的入口|变化和原始证据|
|---|---|---|
|V0 预注册与关键探查|在项目根执行 `python versions/v0/probe.py`|冻结 [假设、阈值与组别](v0/protocol.md) 后，用独立逐帧实现进行测量。[原始结果](v0/raw.json) 中长间隔幅差恰为零，短间隔最大差 8.243，最大重建误差 8.89e−16。|
|V1 预注册实验|[代码快照](v1/source.zip)，运行 `python study.py study --out full`|[证据哈希](v1/SHA256SUMS) 与[七项测试](v1/tests.txt)。[三份独立评审](../docs/reviews/)发现桥内同样携带标签。|
|V2 修正判别问题|[代码快照](v2/source.zip)，运行 `python interventions.py --out controls`|[评审回应和事实变化](v2/changes.md)、[十项测试](v2/tests.txt)、[快照哈希](v2/SHA256SUMS)。|
|V3 几何和种子区间|[代码快照](v3/source.zip)，运行 `python geometry.py scan --out geometry-results`|[变更和结果](v3/changes.md)、[十二项测试](v3/tests.txt)、[复跑对比](v3/rerun.txt)、[交付候选哈希](v3/SHA256SUMS)。|

源代码快照可在单独目录解包运行。建议在项目根执行 sha256sum -c versions/v3/SHA256SUMS 核对交付文件。固定配置的输出由参数和种子决定，初始化计时会随机器负载变化。复跑比较会排除计时字段。
