# P01 · 复现与反例审查

审查任务 `/root/reproduce`，作者 `/root/p01`。V1 冻结提交 `85feba83eac56d6c18ed7150d94cbb63836bbbd6`。核查原始分布、收敛判据、主结论及无限温奇偶对照。运行环境 CPython 3.12.14。

## 预设实验

以下命令在冻结项目目录运行。四个输出的文本或解压后内容全部相同，比较命令退出码均为 0。

```bash
cd /workspace/review60/V1-P01
d=/tmp/review-60-reproduce-P01
python3 -B spin_window.py --study examples/study.json --out "$d/study" > "$d/run.log"
diff -u evidence/study/summary.csv "$d/study/summary.csv"
diff -u evidence/study/settings.json "$d/study/settings.json"
cmp <(gzip -cd evidence/study/curves.csv.gz) <(gzip -cd "$d/study/curves.csv.gz")
cmp <(gzip -cd evidence/study/states.csv.gz) <(gzip -cd "$d/study/states.csv.gz")
python3 -B "$d/probe.py" "$d/study"
```

研究网格的 7,704 条热浴磁化观测与独立公式 m₀[1−(1−tanh(2βJ))/L]ᵗ 最多相差 5.67×10⁻¹⁵。48 条摘要的平衡能量与有限环配分函数导数 −(u+uᴸ⁻¹)/(1+uᴸ) 最多相差 2.23×10⁻¹⁶，其中 u=tanh(βJ)。预设 0.05 阈值下的主结论可以复现。

## P01-R1 · 临界容差把确定入带报为截尾

```bash
python3 -B spin_window.py -L 5 --beta-j 0 --initial plus --steps 30 --epsilon 0.5 --out "$d/parity"
```

Metropolis 报告能量 1、磁化 2、TV `>T`，结束 TV 是 0.5000000000000007。以整数计数重算，设 C₀(11111)=1，每一步 Cₜ₊₁(s)=Σⱼ Cₜ(s xor 2ʲ)，概率为 Cₜ(s)/5ᵗ，均匀平衡为 1/32。逐步作有理数 TV，t=4 到 30 的每一步都恰为 1/2，最后一次超带是第 3 步，正确结果为 **4**。浮点严格比较在物理上自然的周期下界改变了定性结果。L=8 时亦观测到进入 0.5 后由舍入再次“离带”。

建议直接检验上述边界，并给接近阈值的计算提供具有数值依据的判定或明确的不确定标记，同时避免以固定宽限无条件放过真正超带的实例。此问题影响公开允许的容差；原预设 0.05 实验不受这个反例影响。

## V3 独立复核通过

最终复核提交 `b71cf88733037a25d983aa9c1e84e0d04638f445`。审查任务仍为 `/root/reproduce`。以下在冻结的 V3 项目目录运行。

```bash
cd /workspace/review60/V3-P01
d=/tmp/review-60-reproduce-P01/v3
python3 -B spin_window.py --study examples/study.json --out "$d/study" > "$d/run.log"
diff -qr evidence/study "$d/study"
python3 -B "$d/../probe.py" "$d/study"
python3 -B spin_window.py -L 5 --beta-j 0 --initial plus --steps 30 --epsilon 0.5 --out "$d/parity"
python3 -B "$d/extra.py" "$PWD" "$d"
python3 -B spin_window.py --study examples/extended.json --out "$d/extended" > "$d/extended.log"
diff -qr evidence/extended "$d/extended"
python3 -B analytic_check.py "$d/extended" > "$d/check.csv"
cmp evidence/analytic-extended.csv "$d/check.csv"
```

P01-R1 已关闭。原失败例中 Metropolis 的 TV 入带步为 4；热浴为 3，与整数全状态的判定一致。另以 L=3、5、8，两种初态、两种核、T=16，分别取双精度中恰等于 0.5、紧邻它的较大和较小值，对比独立整数全状态传播。1,836 个能量、磁化与 TV 标签全部相同。预设 48 条链和延长至 700 步的 6 条链的所有保存文件重放均逐字节一致，延长组的关联核查表也相同。原验算热浴磁化和有限环平衡能量的最大误差均维持 V1 水平。正温接近阈值时给出数值不确定标记，其筛选宽度仍是文档声明的经验规则。
