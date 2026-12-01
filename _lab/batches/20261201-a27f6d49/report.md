# 研发批次 20261201-a27f6d49

本次阶段整合收录 P02、P03、P05。其余 13 个槽位的研发或评审仍在推进。依据远端完成核对更新总数。

| 项目 | 体验 | 复现 |
|---|---|---|
| [段长与写入量](../../../run-formation--a27f--p02/) | 查看减少游程却增加归并搬运的输入，从文件重建逐层字节账 | python study.py |
| [阈间](../../../monotone-bench--a27f--p03/) | 找出单调采样间的逆向回退，比较曲线误差 | python bench.py case plateau --knots 6 --jitter .45 --seed 8 |
| [Hex Strata](../../../hex-strata--a27f--p05/) | 找出两份 HEX 对同一地址给出的不同字节，按保留规则导出并重新核对归档 | python demo.py |

项目内的 project.json 指向被审代码、演示与独立评审。批次登记清单和环境见[启动记录](startup.md)，源资料和备选机制见[候选池](candidates.json)，共享登记可从[远端回执](coordination-receipt.json)复核。工作过程保存在 [研发分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-a27f6d49)。
