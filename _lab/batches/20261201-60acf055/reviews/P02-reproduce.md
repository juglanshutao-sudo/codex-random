# P02 · 复现与反例审查

审查任务 `/root/reproduce`，作者 `/root/p02`。V1 冻结提交 `f9dd14b0b37ff536e1c4e68d0df5075ebf8746e2`。核查有限期限成功概率、全部固定策略并列、端点和原始输出能否正常导出。运行环境 CPython 3.12.14。

## 预设实验与独立穷举

```bash
cd /workspace/review60/V1-P02
d=/tmp/review-60-reproduce-P02
python3 -B experiment.py > "$d/grid.csv"
cmp evidence/grid.csv "$d/grid.csv"
python3 -B "$d/probe.py" "$d"
```

660 个格子的原始 CSV 逐字节重现。复核程序从设计独立构造三个分布，按当前尝试抽中的时长分支，运行时间恰等于剩余墙钟或截断时计成功，超时后若尚有余量再按剩余时长递归。Luby 序列通过两份前一块加倍增末项生成。逐一核算全部预设得分、固定先知得分、所有并列的截断和预设赢家。共 8,910 个策略及截断计算完全相同。双峰 D=12 时开销为 8 仍严格赢，开销为 9 时恰好平；没有预设格子的 Luby 超过固定家族的先知行。

## P02-R1 · 合法输入只能导出表头

```bash
cat > "$d/rare.csv" <<'EOF'
time,probability
1,1/1000000
5000,999999/1000000
EOF
python3 -B restart.py scan "$d/rare.csv" --deadlines 800 --costs 0 --cut 1 --scale 1 > "$d/rare-out.csv"
wc -l "$d/rare-out.csv"
```

扫描退出 2 并报告 4,300 位十进制转换限制，CSV 只含 1 行表头。固定截断 1 的精确成功率是 1−(999999/1000000)⁸⁰⁰，约分后的分母有 4,801 位。该实例仅有两个输入时长和一个扫描格子；运算和最终导出的规模在普通机器可用范围。建议为精确分数实现受控的大整数输出，并检验导出的完整行与解析式。问题影响文档接受的自定义 PMF，不改变已发表的 660 格结果。

## V3 独立复核通过

最终复核提交 `6ca00731ab957e5ca378eddf99b4207e6e24031c`，审查任务 `/root/reproduce`。

```bash
cd /workspace/review60/V3-P02
d=/tmp/review-60-reproduce-P02/v3
python3 -B experiment.py > "$d/grid.csv"
cmp evidence/grid.csv "$d/grid.csv"
python3 -B "$d/../probe.py" "$d"
python3 -B restart.py scan "$d/../rare.csv" --deadlines 800 --costs 0 --cut 1 --scale 1 > "$d/rare-out.csv"
python3 -B oracle.py study > "$d/variable.csv"
cmp evidence/variable-cutoffs.csv "$d/variable.csv"
python3 -B "$d/extra.py" "$PWD" "$d"
```

P02-R1 已关闭。完整输出成功写出；借助 Decimal 读回分子和分母再转整数，逐项等于 10⁴⁸⁰⁰−999999⁸⁰⁰ 与 10⁴⁸⁰⁰。两个原始实验 CSV 逐字节相同，V1 的 8,910 个策略和截断核算仍通过。

新机制的独立核查使用分拆枚举。对于期限 D、开销 c，将 D+c 枚举成所有部件不小于 c+1 的非降整数分拆，每个部件减去 c 即为一次计算段长。因尝试独立且失败概率可交换相乘，这枚举了全部墙钟用满的段长多重集。对 1,100 个格子的 23,315 个候选直接计算失败乘积，所有最优值及所给见证序列的墙钟和成功概率均吻合。两格有严格收益，分别是零开销和正开销反例。结论限于已知、IID 的时长分布。
