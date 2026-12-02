# 酒样分类边界簿 · 研发与审查记录

负责人为 /root/p15。本批从提交 [f66cffd7](https://github.com/juglanshutao-sudo/codex-random/commit/f66cffd7fa80f1afe345a7c014609b5441b023bc) 的项目子树 `c48d685f66bfb3d309213b25d8ac8774dd5c6bc1` 建立干净副本，执行了 5 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P15.json)

Wine 固定留出集命中 45/45。1,350 组可动特征约束中，909 组找到重预测命中的候选、441 组不可达。第 26 行只越过成对边界时会落入第三类。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/systems_review|[c3973ec5](https://github.com/juglanshutao-sudo/codex-random/commit/c3973ec50962205b376071b85d203577923f3ab5)、[f66cffd7](https://github.com/juglanshutao-sudo/codex-random/commit/f66cffd7fa80f1afe345a7c014609b5441b023bc)|

## 开发演进

- **V0**　逐一只开放一列；1,170 种条件中成对跨界有 399 次被第三类截走，必须同时满足两个竞争约束。
- **V1**　贯通局部训练、模型保存重载、可动列选择和候选重预测。45 个留出样本全部正确，多数类基线为 18/45。
- **V2**　对布尔值混入和极端有效样本误判空集建立回归。改为检查原始类型与精确有理半空间几何，第 26 行极端样本的目标 3 距离为 609770.223407198。
- **V3**　用独立线性规划与 SLSQP 对拍 1,350 组，最大距离差 2.27×10⁻¹³；额外独立 KKT 核对 27,768 个双列组合，外推条件另有尺度回归。

## 复验与适用范围

优化域取连续无界特征，909 个候选中 773 个越出至少一个训练范围。结果解释这一个已存模型的分数，未验证化学因果性。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python cellar.py audit --model evidence/wine-model.json --row 26 --target 3
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
