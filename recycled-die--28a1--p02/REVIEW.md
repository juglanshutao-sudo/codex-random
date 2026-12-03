# 阶段与审查记录

## V0 · 有限预算是否把失败样本藏起来

以 8 组面数与预算为输入，每组对整块重抽和 FDR 各运行一次。穷举全部 B 位串，短前缀提前停止后按其全部后缀计数。检查每面计数相等、已停加逾时为满质量及逾时数与对应闭式一致。3 面给 2 位时 4 条位串中各面各得 1 条、另有 1 条逾时。16 行均通过断言。尚待核对独立的完整用户入口和均值判据。

```sh
python3 -B experiments/v0.py
```

[输入](experiments/v0-input.json) · [独立可运行的试验](experiments/v0.py) · [原始计数](evidence/v0.jsonl)

## V1 · 单次输入到完整报告

实现两法的逐位运行、深度分布、面质量、逾时率、截断平均和完整平均界。1 至 64 面各取 5 个预算设置（含可能重复的设置），得到 320 行记录。早期 4 个测试通过。17 面、B=8 的下界已超过预设节省 20%，但 15 面等案例的有限界不足以判定完全持平。冻结源码是 `20a75a79ecaf9e17b2ddfac7c7a0bdd34035f4d7`。

```sh
python3 -B experiments/v1.py
python3 -B die.py 17 8 --bits 10001011101 --json
python3 -B -m unittest -v
```

[扫描数据](evidence/v1-scan.csv) · [V1 演示](evidence/v1-demo.txt) · [V1 原始 JSON](evidence/v1-demo.json) · [V1 测试输出](evidence/v1-test.txt)

### 三份独立意见

- 文献评审复算了 6、15、17 面，提出证明完整持平族，并要求解释 17 面 6 位时同截断均值、不同逾时率的反例。[意见全文](reviews/literature-v1.md)
- 方法评审检查了 640 个有限区间，列出所有持平面数并指出 3 面宽区间不能证明相等。[意见全文](reviews/method-v1.md)
- 复现评审在冻结树临时副本中重跑 320 行扫描、768 个质量和期望界检查，并反馈缺少独立项目说明和元数据。[意见全文](reviews/reproduction-v1.md)

## V2 · 从估计区间进到精确期望

将余数周期求和接入同一 CLI，把完整均值与节省比例作为独立精确字段输出。保留 V1 的有限预算界，新增搜索上限、闭环与截断状态。加入 61 面、59 与 60 状态边界，3、6、15、17 面精确结果，完整持平列表与同截断均值反例回归。测试增加至 7 项，全部通过。使用 README 说明三种成本口径，研究说明给出持平族和严格获益的证明。此时仍需将解析式与生产轨迹在所有预定的小预算条件下系统对照。

```sh
python3 -B -m unittest -v
python3 -B die.py 61 14 --cycle-limit 59
python3 -B die.py 61 14 --cycle-limit 60
```

[测试实录](evidence/v2-test.txt) · [触及周期上限](evidence/v2-limit.txt) · [精确计算源码](die.py)

## V3 · 全面数逐层核对与预算选择

对 n=1 至 64、两种算法、每种算法每个面数 16,384 条完整 14 位串逐一复算，合计 2,097,152 条。再从生产 `trace` 扩展实际存活前缀并按后缀数加权，逐层与独立计数及公式核对。0 至 14 的截止预算共 1,920 个面数、算法和深度组合。按精确尾概率扫描得到每种面数两种方法逾时率至多 1% 的最小预算。17 面为 8 和 35，15 面都为 8，进一步检验了同成本和不同成本的实际决策后果。

```sh
python3 -B experiments/v3.py
bash experiments/verify.sh
```

[全表](evidence/v3-census.csv) · [项目复验输出](evidence/v3-check.txt) · [当前演示](examples/demo.txt)

本页 V2、V3 结果为作者重跑记录，独立意见对应页中标明的冻结版本。独立终验由批次审查者另行记录。

## 冻结版本终审回执

已在声明范围内通过。经验证的代码提交为 e06f469f66b64b6fc86747a565d83182c7b6b6f4。

- [/root/lit 的复验记录](reviews/literature-final.md)
- [/root/method 的复验记录](reviews/method-final.md)
- [/root/reproduce 的复验记录](reviews/reproduction-final.md)
