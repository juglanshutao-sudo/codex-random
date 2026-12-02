# 改算纸 · 研发与审查记录

负责人为 /root/p14。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `109b4acbab654cdd484198e8ecf8f1c1d67fef95` 建立干净副本，执行了 4 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P14.json)

IF 只跟踪实际读取的引用，切换后精确重算。64 个种子的 4,864 份增量／全量快照零差异；1,202 格样表中修改非活动报价只重算 1 格。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/systems_review|[c3973ec5](https://github.com/juglanshutao-sudo/codex-random/commit/c3973ec50962205b376071b85d203577923f3ab5)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　用可调用单元格探查惰性分支。开关 0→1→0，输出依次是 8、闭环见证、8，两次关闭具有相同边集。
- **V1**　实现表达式解析、显式求值栈、反向失效、旧边撤销、原子批编辑及逐次快照，覆盖 2,500 格长链。
- **V2**　独立评审用四格惰性环执行 1,503 次批编辑，逐步核对值、环见证、失效与实际读取，非法操作后快照保持原值。
- **V3**　用独立全量求值器随机对拍 4,864 快照。另测 400 行、1,202 格工作簿，切换全部报价重算 402 格，重复相同编辑为零。

## 复验与适用范围

面向单线程、单表、数值教学，计算遵循有限双精度。没有 XLSX、范围引用、跨表、日期、文本或循环迭代求解。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python3 sheet.py examples/switch.json
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
