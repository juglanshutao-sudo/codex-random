# 阶段与核验

|阶段|实际变化|证据|
|---|---|---|
|V0 可行性|在登记前的小试中用两种分布验证同一估计在偏斜目录和均匀目录表现不同。比较过 Quadrat Richness，明确本项目预测条件概率质量。登记前选择包含反向结果的一组检验。|[可复算小试](evidence/pilot.py) · [小试输出](evidence/pilot.txt) · [固定方案](PROTOCOL.md)|
|V1 完整实验|实现对频次估计、三种生成分布、可独立重放的随机流、成对损失及命令行错误处理。15 个单元各抽取 512 个样本，六个基础测试通过。|受审 V1 项目树 `78fc7d6e868ed62ab7b24c5c409e88627248bcbc`。[原始数据](evidence/reference/trials.csv.gz) · [配对差](evidence/reference/paired.csv)|
|V2 独立审查修正|补全三项来源及基线信息范围，把主结果换算成直观的概率百分点。给重放命令加入逐券次数和生成概率，读者能直接核算一个 Zipf 样本的未见质量。增加验算详细输出与普通重放完全一致的测试。|[逐券实例](evidence/replay.json) · [测试](test_study.py) · [问题及复验报告目录](../_lab/batches/20261201-423832b170/reviews/)|
|V3 研究深化|从多项分布一阶及二阶占据事件推导误差一阶矩及均方风险。在小目录独立枚举全部有序样本核查解析式。将每格期望真值、各估计的偏差与均方误差逐项对照模拟均值和标准误。另推导出 n=1 时经验零值与单例法排序翻转的明确条件。|[45 个理论风险值](evidence/exact.csv) · [105 组期望与模拟比较](evidence/comparison.csv) · [独立枚举测试](test_risk.py) · [误差图](evidence/risk.png)|

## 复核记录

作者在 CPython 3.12.14 / Linux 运行九个测试。重新生成标准实验后，原始压缩表、两个汇总表及运行清单四个文件逐字节一致。另行生成解析表、比较表、逐券实例，分别与交付版本逐字节一致。7,680 份样本的 64 位流种子各不相同。均匀目录的模型与真值在全部 2,560 份样本上完全相等。解析计算包含单一券、n=1 的退化情况；在该条件下单例估计为 1 而真值为 0。发布用图由 Matplotlib 3.10.8 依据解析表生成并打开检查过。

从项目目录依次运行以下命令，复用新建的 rerun 目录。

```sh
python -B -m unittest -v
python -B observatory.py study rerun
diff -r evidence/reference rerun
python -B finite_risk.py > rerun/exact.csv
cmp evidence/exact.csv rerun/exact.csv
python -B compare.py rerun/trials.csv.gz > rerun/comparison.csv
cmp evidence/comparison.csv rerun/comparison.csv
python -B observatory.py replay --family zipf11 --size 8 --rep 7 --symbols > rerun/replay.json
cmp evidence/replay.json rerun/replay.json
```
