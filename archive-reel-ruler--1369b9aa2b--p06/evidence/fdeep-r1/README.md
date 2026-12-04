# 胶片卷尺 · LibreOffice 交接复验

工单 `FDEEP-1369B9AA2B-P06-R1`。测量底稿由人造的 5 卷组成，展开后有 6 个速度情景，每个情景 20 列。两组都从同一份原清单出发，先用真实的 Calc 生成 XLSX，再由 Calc 导回 CSV。两组的导出参数相同，导入时一组将 20 列指定为文本，另一组使用通用格式。

## 复跑

在项目目录运行以下命令。复跑脚本为每组创建工作簿和导回 CSV，并直接调用原来的 `ruler.py --verify … --against examples/calc-bench.csv`。结果目录须是新路径。

```sh
run_dir=$(mktemp -d)
python3 -B evidence/fdeep-r1/replay.py "$run_dir/run"
python3 -B -m unittest -v
```

脚本要求系统有 `soffice`（可用 `SOFFICE` 指定可执行路径）。它从实际生成的工作簿读取单元格类型和值，解析 CSV 后逐字段计数，并检查测量底稿与原清单运行前后的 SHA-256。详细导入导出参数见[复跑脚本](replay.py)和[交接命令](../../calc_handoff.py)。

## 实跑结果

宿主为 LibreOfficeDev 26.8.0.0.alpha0，构建 `2c87e51eeaa2b413ff4ae097b2705eea1995d8e5`，以无界面模式调用 Calc。此处记录合成数据在该宿主中的交接表现。

|核对项|20 列文本|通用格式|
|---|---|---|
|首个卷号（A2）|`000123`，文本|`123`，数值|
|片包直径上限（E2）|`6.40`，文本|`6.4`，数值|
|首条依据（K2）|中文、逗号、引号与 µm 原样保留|同原清单|
|与原清单字面相同的数据字段|120 / 120|106 / 120|
|原校验器结合测量底稿|退出 0，5 卷 / 6 情景|退出 2，缺少卷号和速度组合 `('000123', '24')`|
|交接命令收回工作簿|写出已核对的 CSV|退出 2，无回传文件|

字段计数排除表头。120 项相等指 CSV 解析后每一格的文字相等，包含数字的小数位；CSV 换行和引号的编码形式可随宿主变化。

- [运行报告](owner/report.json) · [单元测试输出](owner-tests.txt)
- [合成测量底稿](../../examples/calc-bench.csv) · [原清单](owner/catalog.csv)
- 全列文本的[工作簿](owner/text.xlsx)和[导回 CSV](owner/text.csv)
- 通用格式的[工作簿](owner/general.xlsx)和[导回 CSV](owner/general.csv)

独立评审从提交 `4fed96894b2ede8043747208c0c5e65b25e9942e` 导出干净副本，重新生成两组工作簿。文本组的 115 个非空数据格均为字符串，5 个空格在导回后仍为空。评审另用 Calc 打开并重新保存文本组 XLSX，交回后 120 个字段仍逐项相同。[独立评审回执与实跑记录](independent/README.md)

指定基线提交为 `2cb25abb990d5c673b575d37a2c48078cc350a00`，P06 项目树为 `21301375237c810e1e68b819feda75470a312482`。估算和原校验器均在 `ruler.py`，其 Git blob 为 `fa5a5ec28457ff56fd5acbaf3b4bd73ffa93231e`。
