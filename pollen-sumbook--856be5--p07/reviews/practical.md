# P07 独立实用评审

评审人是本批 `/root/practical_panel`，未参与核算逻辑、数据转录或原验证。冻结提交 `e91ef19a`。2026-12-03 于 Linux、Python 3.12.14 下操作；核对真实工作簿时另用 openpyxl，产品无需该依赖。

## 实际核对

- 将 core 输入复制到新目录，调用 `import`，再对已归档的制样执行 `export --policy with-sedges.csv`。另开进程从 `results/inputs` 运行 `trace A Pinus`，百分比 40，浓度 25000 grains/cm³。默认分母下为 50%，浓度不变。原 8 项测试全部通过。
- 除作者 `tools/furamoos.py verify`，我直接用 openpyxl 的表格值读取原 XLSX，取前两工作表 B/C 为联合键，F/G 两属分别计算 `100·F/(F+G)`。144 个键完全匹配，134 对差值小于 10⁻⁹ 个百分点，10 对不同，位于 21–30 cm。该对照没有恢复论文的完整陆生分母，也没有验证未发表的逐样品体积。

## P07-1 中 · 已知没有加入标记被报告为未知

复制训练样例，在 `preparations.csv` 把 A 行末三列从 `2,L20,1` 改为 `2,,0`，其余输入不变。导出成功。A/Pinus 为 50% 且浓度缺失，浓度状态为 `dose_unknown`，审计的 `added_markers` 空。零片确认没有加入批次标记，应该保留已知的零，`missing.csv` 应说明 `dose_zero`。当前 `pollen.py:158` 在批次均值未知时丢弃零片信息。负责人为 P07 作者。复验须包括 batch_id 空和批次存在但均值空、片数确为零，与片数未知对照。

## P07-2 中 · trace 未定位制样、批次、分类定义行

重开 `results/inputs` 后，A/Pinus 的 trace 展开各段 `scopes.csv` 和 `counts.csv` 行号；批次 L20、均值 20000、体积 2、片数 1、分母定义虽然都有值，却没有 `batches.csv`、`preparations.csv`、`policy.csv` 对应行。大批量数据必须另行人工查找，审计员不能直接从当前命令回到各量来源。位置在 `Ledger.__init__` 和 `Ledger.trace`。负责人为 P07 作者。复验须重排三个表，并用替代分类表导出、重开后检查各实际行号，不得硬编码原样例行号。

**V1 结论为退回。** 未闭项 P07-1、P07-2。真实工作簿只提供已有制样记录与作者发表值，本评审未进行显微镜观察。
