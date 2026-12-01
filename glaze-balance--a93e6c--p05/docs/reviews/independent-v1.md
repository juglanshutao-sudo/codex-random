# P05 · Glaze Balance 独立工程评审

任务 20261201-a93e6c-P05，评审人 /root/review_tools，2026-12-01 UTC。用 git archive fca10fdc1bc149007c1e971430f53ad2fe655aca:glaze-balance--a93e6c--p05 导出至独立空目录。Linux x86_64，Python 3.12.14。检视 README、docs/charter.md、examples/studio.json、glaze.py、原测试和教材证据。以下记录针对该快照。

**判断**　公开长石分析换批、各原料贡献、单独归一化、质量与来源追溯均成立。闭合度恰等于 98% 的合法输入有误拒，需修正后重验。

- **真实批次与参照。** 独立打开 Ron Roy 文章核对第 12/13 页样品 A、1 的 XRF 数字；实际批次与工作簿吻合。40/30/20/10 是组合示例。在 Glazy 原教材核对 K₂O/CaO/Al₂O₃/SiO₂ 的公布 UMF 0.26/0.74/0.41/3.71。项目的教材输出在预设 0.02 内。对比 Digitalfire 的双配方工作方式，本项目可逐项出示分母和贡献；与 CMW 的分组思路相应，熔剂参数可明列。共享配方资料库、烧成检验和对原料误差的统计估计超出这组验证。[原料分析](https://www.ronroy.net/analyses/custer-article-.pdf) · [教材](https://help.glazy.org/concepts/analyses)
- **端到端。** 执行 python -B glaze.py examples/studio.json archive replacement --trace，再用 --json 输出到新文件。独立重新读取 JSON，核对文件 SHA，再用 Decimal 从工作簿逐料乘以克数、按氧化物独立求和、用摩尔质量和各批熔剂摩尔数重算全部 UMF。旧/新批分母 0.2642314688 / 0.2538293059 mol，LOI 10.286 / 10.306 g，残差 −0.088 / +0.040 g。SiO₂ +1.520 g，K₂O −0.664 g。逐料贡献差加总回各氧化物的 UMF 差。textbook 的本次 JSON 与预存 JSON 全对象相等。
- **边界与错误。** 新构造 100 g 灼烧基纯 CaO，LOI 43.9%，实得约 56.1 g 与 UMF=1；改选只含 Na₂O 的分母，返回 2；重复 JSON 键返回 2。原有 7 项测试通过。
- **中等问题。** dry，CaO=0.02%、SiO₂=64.07%、LOI=33.91%，100 g。十进制和精确为 98.00%，glaze.py 的 analysis 将氧化物浮点求和后再加 LOI，所得 97.99999999999999；CLI 返回 2，并显示“analysis closes at 98%”。影响合法端点的接收，工作室不应被迫增改测量百分数。复验应覆盖 98、102 及紧邻外侧值，保持拒收明确越界的数据。

原始终端输出保留完整输入 JSON、命令、异常、十进制复算值及测试结果。
