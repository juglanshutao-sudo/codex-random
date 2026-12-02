# P07 Reciprocal Log · 最终独立复验

**通过。** 复核人 workflows。从 `2cab70e286008143cab814abb6dedaa1a326a0fd` 单独归档项目。Linux、Python 3.12.14。用与实现独立的枚举和手算容量例验证了新旧路径。

| 实际检查 | 输出和独立核对 |
|---|---|
| 40 场小样本 | 对全部 322 行重新从 CSV 读回候选、分钟差、X-QSO 和状态；与穷举结果逐行相同。67 no-reciprocal、141 ambiguous、106 confirmed、8 unpaired-competing。错误模式返回 2，stdout 长度 0。 |
| 密集但有分组的样本 | 左侧 25 条在 18:00、20 条在 18:03，右侧 21 条在 18:01、20 条在 18:03，容差三分钟。最大 41 对，最小总代价 21 分钟。只有同组可成为最优边，故有 25×21+20×20=925 个物理行对。两侧 CSV 总共 86 行、1,850 条有向引用；逐条对端集合正确。仅左首组的 25 行可能落单。 |
| 输出规模门限 | 同一分钟 500 对 501 条记录，250,500 个潜在行对，超过 250,000 门限。实得 1,001 行 manual-cluster。 |
| 四站真实子集 | 全集 14,281 行；submitted 导出 18 行，即 9 次互证通联；issues 无数据行。逐一复核 18 行双向指针、相反分钟差及双向交换值，均一致。对其中的呼号对过滤得到 6 行，与完整集合直接筛选相同。 |
| 项目测试 | python -B -m unittest -q 实测 5 项通过。 |

独立命令为 `python -B /tmp/workflows-final-07/check.py`、`python -B /tmp/workflows-final-07/v3.py`。实际产品按 `python -B reciprocal.py --format csv --minutes 3 A.log B.log` 和相应 --view、--pair 参数运行。公开样本只保留统计，未附联系行或个人头部。四站子集不能外推整场比赛的确认率，正式成绩仍由主办方裁定。
