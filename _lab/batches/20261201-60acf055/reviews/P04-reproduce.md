# P04 · 复现与反例审查

审查任务 `/root/reproduce`，作者 `/root/p04`。V1 冻结提交 `11fcc160708601654408edc3002e25123930e92f`。核对重放、窗口条件率、离散标定区间，以及排序对标定预算的敏感性。运行环境 CPython 3.12.14。

## 重放与独立穷举

```bash
cd /workspace/review60/V1-P04
d=/tmp/review-60-reproduce-P04
python3 -B alarm.py study examples/shift.json --out "$d/study"
diff -qr evidence/study "$d/study"
python3 -B validation/simulate.py > "$d/simulation.csv"
cmp evidence/simulation.csv "$d/simulation.csv"
python3 -B "$d/probe.py" "$PWD" "$d"
```

五个原始研究文件和 20,000 班/工况的模拟 CSV 全部逐字节重现。独立设 T=7、start=3、length=2、p₀=1/4、p₁=2/3、加减分 3/2。对全部 128 条加权路径，从各时间之前的所有后缀求累计分数，并直接查找连续子串。两族含 off 的合计 8 个候选，其提前、窗内、窗后、无警的概率及窗内条件率全部与精确分数 CSV 相同。默认主实验支持 H1，反驳 H2。

## P04-R1 · 复制区间端点会换到另一条规则

默认终端承诺在 `[0.04761719020773097, 0.09474974364222996)` 内选择 (6,3)。将原 JSON 的 budget 改成引号内的显示下界，重新运行 `alarm.py study ... --fractions`，实际得到 (7,3)。下界精确值为 476171902077309740495999258135681230801/10⁴⁰，略高于打印值；改用该精确值则恢复 (6,3)。这会令 90%、持续 3 件的优胜者由 CUSUM 切换到游程。建议导出可复制的精确端点，并将近似展示明确标记，在分数模式下直接打印精确区间。内部有理数标定正确，问题在使用者可观察的区间说明。

## P04-C1 · 邻近预算下的事后敏感性检测

仅改 budget 为 0.04，默认 CUSUM 阈值从 6 升至 7，游程仍为 3。中幅长脉冲的条件检出率为 CUSUM 42.7219%、游程 38.1392%；高幅短脉冲为 16.4230% 和 73.7846%，排序确实逆转。这是新条件上的独立反例，不改变 5% 预设检验的判定。小样本穷举和独立模拟验证针对合成独立序列，均无法推断真实质检过程的相关性。

## V3 第一轮独立复核

受审提交 `2211b6fad259161b9656524b0dc10b930118e8f5`，审查任务 `/root/reproduce`。

```bash
cd /workspace/review60/V3-P04
d=/tmp/review-60-reproduce-P04/v3
python3 -B alarm.py study examples/shift.json --out "$d/study"
diff -qr evidence/study "$d/study"
python3 -B "$d/../probe.py" "$PWD" "$d"
python3 -B validation/simulate.py > "$d/simulation.csv"
cmp evidence/simulation.csv "$d/simulation.csv"
python3 -B sensitivity.py examples/shift.json --budget 0.04 --budget 0.05 --out "$d/sens-dec"
diff -qr evidence/sensitivity "$d/sens-dec"
python3 -B sensitivity.py examples/shift.json --budget 0.04 --budget 0.05 --fractions --out "$d/sens-exact"
python3 -B "$d/extra.py" "$d"
```

P04-R1 已关闭。终端与新 JSON 将精确下界作为有理数字符串提供，复制后确实选择 (6,3)，另显示为近似的旧值产生预期的 (7,3)。原始实验、固定种子模拟、新事后敏感性实验均逐字节重现。独立七步的全枚举仍通过；读取单规则的精确原始数据和混合权重，逐条以加权的 4 个互斥概率、入窗率及条件率重构 432 行混合结果，全部精确相同。

P04-R2 为第一轮 V3 新引入的长分数导出回归。取 T=900，start=1，p₀=p₁=1/100000，length=1，两族唯一阈值均为 1，加减 1 分，budget=0.1。执行 `python3 -B alarm.py study /tmp/review-60-reproduce-P04/v3/long.json --out /tmp/review-60-reproduce-P04/v3/long`，初版 V3 以 2 退出，报整数十进制转换超过 4,300 位。V1 用相同输入正常写出 3,600 行时间线。V3 每次运行都用 str 打印精确下界，其分母为 10⁴⁵⁰⁰。已向作者发出修复要求，须核对默认导出及精确边界复制后重新输入。
