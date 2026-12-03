# P06 探空对流层顶复核 · 独立产品评审

批次 20261202-88ba674b，create_batch。评审 /root/review_tools，回报 /root，未参与实现。初审提交 `311d36e5a6ea0cd81c410525cce00688c9cd9f0e`，最终复验 `d10fef5dc0d058f7c85adff5791fc30f5d7cae16`。逐一比对项目文件与冻结提交的 blob 摘要，临时副本内运行。

## 真实输入与输出

```sh
python sonde.py samples/corpus-christi-20260101-00.txt --at 14600 --trace --levels --format jsonl --output report.jsonl
python sonde.py samples/corpus-christi-20260101-00.txt --include-knots
```

Corpus Christi 单次文件 SHA-256 为 2e133314352675916e88ec61f9f9d451acdcf4cc68807f7a8101ef7e220e359d。直接读取第 2 列 subtype 和第 17–21 列位势高度，371 层有一条原报，物理第 138 行为 14764 m。另把每个实测结点间温度线性内插到整米，对每个候选上方 1 至 2000 m 逐米计算平均降温。规则网格首次通过为 14800 m，14600 m 候选的最大约 7.142857 °C/km，至 2 km 终点却为 −0.800608。14764 m 上方的最大值约 1.149425。ZIP 只含同一文本时，逐次 JSONL 与文本输入逐字节一致。删除末层再输出到已有标记文件，程序退出 2，诊断 NUMLEV 371、实际 370，原输出保留。

## 初审反例与最终复验

用随附报头及第一条层记录构造四层：把报头切片 [32:36] 换为右对齐的 4，层的 subtype 置 0，按定宽覆写高度 [16:21] 与十分之一度温度 [22:27]。四对 (m, °C) 为 (5000,−10)、(5100,−10)、(6500,−20)、(7000,−19)。运行 `python sonde.py island.txt --at 5000 --format jsonl`。初版在 5100→6500 的 1400 m 缺口停止，只给出 unresolved/gap、5100 m 见证和 0。用两个实测温度直接计算，(−10−(−20))/1.5=6.666667 °C/km，足以否定 5000 m 候选，上方缺口无法抹去这条观测。

修订版返回 rejected/window_lapse，见证第 4 行、6500 m、6.666666666666667 °C/km，barrier 仍为 gap。再把两条上层温度均改为 −10 °C，输出 unresolved/gap，符合缺口不能证明整窗合格的口径。读过分支实现，遇到不可插值的段后仍逐一核对可用实测点，候选温度本身无法确定时继续保留未决。

新加的实际结点加网格入口在原样本报 first_confirmed/14764 m；擦掉全部 subtype 台站标记后，默认网格仍为 14800 m，合并实际结点仍为 14764 m，站报数组为空。重新读取两份年度 TSV，逐行比对日期与小时的 683 项相配，671 项最低通过高度值发生变化；新表状态数为 673 次 first_confirmed、2 次 earlier_unresolved、8 次 insufficient_coverage。

**最终判定：所审工作流及原反例通过。** 原始大 ZIP 未在此独立审查中逐次重算，年度覆盖只签核已交付两表的一致性。对气象精度的核验限于随附完整单次探空与人工反例。
