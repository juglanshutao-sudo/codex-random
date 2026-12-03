# P02 冻结终验 · 复现与反例

批次 `20261202-bd335369`，独立审查人 `/root/research_reproduce`，2026-12-03 UTC。被验版本 `70d40871d7dd54749623e429940461bf62fd18f4`。Linux x86_64，CPython 3.12.14。从仓库根目录导出本项目的冻结树后，在临时目录执行。

```sh
review_dir=$(mktemp -d)
git archive 70d40871d7dd54749623e429940461bf62fd18f4:compound-wrap--bd335369--p02 | tar -x -C "$review_dir"
cd "$review_dir"
python -B run.py sweep --out replay
python -B verify.py
python -B check_bounds.py > bounds-replay.json
python -B followup.py --out new > followup.txt
cmp bounds-replay.json results/followup/v2-bounds.json
cmp new/precision.csv results/followup/precision.csv
cmp new/budget.csv results/followup/budget.csv
```

**通过。** V2 修复了合法输入上正遗漏概率界显示为零的问题。V3 在原定样本中的选择频数和高精度趋近均通过独立计算。

- **V2 的关闭证据。** 从正常 CLI 重放两例，十进制上界为 2.096272483e−28505 与 8.922462952e−488，输出 JSON 与归档逐字节一致。新例设步幅恒 5、λ=2.25、L=3、K=1、θL=58，查看第 1 桶。第 23 次事件使总幅值为 115，处在参考范围外且 115≡1 (mod 3)。直接算得其单项贡献为 3.353534581e−973。返回十进制界 1.402806254e−896，数值兼容字段为 5e−324，均覆盖该正项。
- **原始数据。** 162 行主扫描及四个主表文件重现，原验证通过。后续 180 条预算条件、20 条精度测量、预算摘要及终端报告与归档逐字节一致。152 次有选择且成功，固定倾斜 20 的成功数为 128。28 次弃权中有 21 次在网格上仍有可用选择。
- **留出条件独立核对。** 从 CLI 逐个重放两种新增步幅上的全部 60 个建议。0/17 各半时，用 17×Poisson(λ/2) 的解析质量逐桶计算。2/5/11 时，把三类次数拆成均值 λ/4、λ/2、λ/4 的独立泊松，枚举满足 2a+5b+11c=k 的所有三元组。各自 30 个建议的前缀最大误差除以目标容差，最大值分别为 0.062508 与 0.009503，均小于 1。
- **高位桶的独立精度对照。** 用 mpmath 1.3.0 直接在复单位根上提取 64 点变换第 63 个系数，用独立 Poisson(0.5) 的 1/7 步幅拆分同余和作 110 位参考。θL=40 下，40、64、90 位算术的绝对差依次为 5.87e−24、4.62e−47、8.92e−75。两种实现的舍入残差略有差异，但均趋近同一正概率，binary64 的负读数可重放。

经验舍入预算在这 180 个条件上评估。弃权时也可能存在可行倾斜，向其他步幅或容差推广仍需要新的数据。
