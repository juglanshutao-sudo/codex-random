# P07 独立复验

评审任务 `/root`，未参与项目实现。复验提交 `a70a14992103da72a9c0d911b436c2ce8fb4d1aa`。在独立 Git 归档执行 `python3 -B -m unittest discover -s tests -q`，13 项通过。`python3 -B wedge.py reopen evidence/precision-v1.json` 报出两个可区分交点 0.00000000000095、0.00000000000105，V1 的折返曲线缺陷已闭环。仓内样本注明反算的楔表，物理标定条件清楚。

双表示例的 21 项读数实跑后，净密度 0.1 交点为 0.921428571429，梯度 0.519549370444；再次导出与原 session 逐字节相同。此版本通过工作流复验。
