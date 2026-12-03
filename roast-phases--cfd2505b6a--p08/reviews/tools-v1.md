# 两锅之间 · V1 独立工具评审

任务 P08，批次 20261202-cfd2505b6a。冻结提交 17bc362c84adf10cff690a3b983492e0406da21f。评审者 review_tools，未参与实现。Linux x86_64、Python 3.12.14；在从该提交逐 blob 还原的临时副本内运行。

## 输入到交班图表

```sh
python -B verify.py
python -B roast.py examples/A.csv examples/B.csv --out fresh
diff -qr fresh sample-report
python -B roast.py examples/mapped/baseline.csv examples/mapped/repeat.csv --map examples/mapped/columns.json --out mapped
python -B verify.py /tmp/cfd-p08
```

fresh 的 6 个文件与交付示例逐字节相同。褐变时差 +10 秒，共同覆盖 87.5%，平均绝对温差 1.54 °C；干燥、发展分别 +15、−10 秒。双温标中文映射示例首段时长相差 10 秒，三段覆盖完整且均差零。离线检查还覆盖原输出保全、缺失或冲突锚点、跨零绝对积分与零覆盖。使用 README 固定提交的四份上游 Artisan 测试夹具（命令自行核对 SHA-256），profile1/2 三段时差分别为 −58、+75、+101 秒，profile2/4 为 +86、−121、−70 秒，后者有一次旧时钟进位；profile3 缺 DRYe 被明确拒绝。阶段对齐与原钟查表适合人工核查复烘差异。上游测试验证格式，示例验证算术，本次未操作烘焙机或验证风味因果。

## 需修复的来源行

```sh
cp -r examples/mapped side
python - <<'PY'
from pathlib import Path
p=Path('side/events-A.csv')
p.write_text(p.read_text().replace('黄,10','\n黄,10'))
PY
python -B roast.py side/baseline.csv side/repeat.csv --map side/columns.json --out sidereport
cat -n side/events-A.csv
cat sidereport/events.csv
```

侧表中黄、爆、落实在第 4、5、6 行；导出的来源却依次为第 3、4、5 行。阶段数值依然正确。read_rows 在枚举前先去掉空行，影响依来源查找原始锚点。建议为每条 CSV 记录保存物理起始行，并把这个位置用于主数据、侧表及诊断；附带检查引号内换行。V1 的正常比较、文件保全和上游格式检查通过，审计定位需修复后复验。
