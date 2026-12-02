# 独立评审后的修正与深化

## V2 评审发现与修正

独立评审对 V1 提交 `1eaaeb7700a42d2fe4fa1e744aecd69d54677b05` 的三个电压、电流见证做了节点电流守恒复算。与计算器输出相对差小于 1e-13。评审同时指出选好的元件仍需人工判别耗散，且其极值可能在阻值区间内部。[原评审](../../_lab/batches/20261201-af1d1e5384/reviews/P08-workflow.md)

作者在原命令 `python3 ladder_fit.py examples/bench.json examples/drawer.csv --json` 上复现。V1 返回 feasible，候选中没有耗散值或功耗核对状态。V2 在普通终端及 JSON 中输出上下臂的标称功耗，并显式报告未给出额定值。台架案例上下臂分别为 0.545779、0.290061 mW。原有测试加入独立 P=VI 断言，5 项通过。

## V3 连续区间的元件功耗

引入 `max_mw` 批次字段、解析验证和全区间两臂峰值判别。上臂用最小并联下臂求匹配点，下臂用最大负载和最小上臂求戴维宁匹配点。实际见证、余量和失败原因可导出。四列旧库存仍可直接运行并标记额度未知。

用两个新增端到端案例对比。夹具中标称 61.609 mW 的 620 Ω 上臂可能达到 65.751 mW，把允许 62.5 mW 的料号放在上方会失败。内部匹配反例中两个端点和标称点全部低于 35.99 mW，而区间内达到 36 mW。测试还在 18 个含有限或开路负载上界的组合中，以独立节点方程遍历 13,122 个工况，对每个功耗见证直接重算，并验证网格工况均不超过报告上界。

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 -B ladder_fit.py examples/bench.json examples/drawer.csv
python3 -B ladder_fit.py examples/fixture.json examples/fixture.csv
python3 -B ladder_fit.py examples/thermal.json examples/thermal.csv --json
```

三个 CLI 样例分别有 1/33、1/7、0/2 种装法通过，退出码分别是 0、0、1。功耗上限边界另测 36 mW 恰好允许，空白、零、负数和非有限值按输入错误返回 2。使用的耗散上限由设计者给定，此处未实测封装温升、降额曲线或热瞬态。
