# V1 独立评审与 V2 勘误

冻结的 V1 为 `8ca6562fc9f51f725756d8fb90431bec6e1b5da0`。三份报告由独立评审人员撰写。以下为项目负责人在 V2 的实际处理，V3 的三份复查均已完成。

| 评审 | 指出的问题／建议 | 修改及验证 |
|---|---|---|
| [复现](../_lab/batches/20261202-3a62e0c216f4/reviews/reproduction/P01.md) | 原始六项输出可逐字节复现。交替日程的 0.2 和 0.4 秩亏，两个点仍可精确拟合模 5 类别信号。 | 对病态的 FFT 正规方程直接构造带截距的最小二乘，使用整数余数计算相位并保留投影。完整和漏采条件下，模 5 指示信号应取低频 0.2，R²=1；两种情况均通过。 |
| [方法](../_lab/batches/20261202-3a62e0c216f4/reviews/method/P01.md) | 完整观测第 3 组试次 62 的 0.1 与 0.3 为等价峰，浮点极差错误选中 0.3。 | 将各频点解释方差比例与全局最大值比较，绝对差≤10⁻¹² 取最低频。以旧版和新版运行同一回归，第 3 组试次 62 由 0.3 改为 0.1，命中由 1 改为 0。无噪声相位、漏采和逆序频率网格已列入回归。 |
| [问题与文献](../_lab/batches/20261202-3a62e0c216f4/reviews/literature/P01.md) | 支持限定于固定日程的结论，建议展开组间变动；文件哈希确认文本身份。 | README 展示四组优选相对随机净命中数 +5、−9、−9、−10。条件性解释与原方案继续适用；无第三方时间戳证明立案时间。 |

## 修订影响

以相同环境、主种子及原方案重新生成完整主实验，逐行比较冻结的 V1 与 V2。6,144 条记录中仅 1 条改变，交替日程完整观测找回数由 682 降为 681。优选相对交替差值修订为 +8.984375 个百分点，95% 配对区间 [+5.56640625, +12.59765625]。随机对照的完整／漏采差值及区间、两个回收判定、设计判定均与 V1 相同。候选表、频窗、日程、配对注入四个文件逐字节相同。README 结果表和图使用修订数据。

| SHA-256 | V1 | 修订数据 |
|---|---|---|
| recoveries.csv | `29d248f2687ff2ec4bbbda1ba8d43e79b68ce8f6c108fbd2f338c461b74c6898` | `1ecafa56543f6facad962f65b05a0468dbf0239164f6f01f2fce395aeeaf7bec` |
| summary.json | `2b8d952b157bb83d758b54ca7879de28f1ea1a9b8a278bdf0115f5f4878d94bf` | `8c67a979d3a2eceb1e6a9fe4ddd93e439f7aac7d1293edb8175131a068c8b471` |

```bash
python -B replay_trial.py --group 3 --trial 62
python -B -m unittest -v test_alias_regression
python -B cadence.py run --out checked-primary
diff -qr demo checked-primary
python -B alias_probe.py study --out checked-sensitivity
diff -qr alias-demo checked-sensitivity
```

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
