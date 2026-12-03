# 独立评审与处理

V1 归档由系统评审者 `/root/systems_review` 独立执行，使用 CPython 3.12.14、g++ 14.2.0 和 Tessil robin-map v1.4.0。评审给出逐前缀字典对照、4000 步真实 C++ 语义对照、可重现的满环快照反例和两种热点负载。详细命令、哈希、样本数量和评审者原结论见[独立报告](../_lab/batches/20261202-3a62e0c216f4/reviews/systems/P16.md)。

| 独立反馈 | 修改与复查 |
|---|---|
| 二槽的两条路径分别越过 0→1、1→0。V1 的独立 inspect 接受了不可能经线性探测生成的完整环。 | V2 检查是否存在未被跨越的环边。运行 `python3 -B ledger.py inspect examples/forged-cycle.json` 退出 2 并给出完整环证据。绑定原负载还会定位第一处布局差异。 |
| 热点命中与缺失的比例可颠倒均值排序；总写槽成本未进入原先的同类查询 p95。 | V3 四种查询混合加一种含修改配方，共计 520 条配对原始操作；预填排除。首次交换既能按名字解释也能在展开的普通负载第 9 步重放。见[成本结果](evidence/mixed-cost.txt)与[真实逐槽记录](evidence/mixed-reinsert.txt)。 |

项目负责人复查命令为 `python3 -B -m unittest -v test_ledger`，15 项通过。小容量全枚举、负例与重放均为本地工程测试。V3 已提交批次负责人安排独立终验。

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
