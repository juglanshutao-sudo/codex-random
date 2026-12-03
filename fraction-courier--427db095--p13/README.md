# 质数信使

从两个计数器的搬运程序出发，看看一台只有整数乘除的机器怎样判断 A 是否为零。项目包含可编辑的汇编、可重装的有序分数清单、符号表和每个指令边界的对照记录。运行环境为 Python 3.10+ 标准库，在 CPython 3.12.14 验证。命令均在本目录运行。

## 从源程序走到最后一个整数

~~~sh
python -B courier.py compile examples/transfer.ctr --symbols transfer.symbols.json > transfer.frac
python -B courier.py compare examples/transfer.ctr transfer.frac --a 3 --b 1
python -B courier.py compare examples/transfer.ctr transfer.frac --a 0 --b 1
python -B courier.py raw transfer.frac 120
~~~

源码每一行以标签开头，首行可执行指令是入口。支持 `label: INC A target`、`label: DEC A positive zero` 和 `label: HALT`。寄存器可选 A、B。DEC 在正值时减一并走第一个目标，零值保持并走第二个目标。两个跳转都可回到当前标签。井号至行尾为注释。分数文件每行一个正的 p/q，可带注释，适用顺序自上而下；空表立即停机。

以标签质数 L 编码整数 L·2ᴬ·3ᴮ。可在符号表中查到 take=5、give=7、done=11。运行起点 120=5·2³·3。第一条 13/10 将它变成 156=13·2²·3，临时质数 13 表示即将跳到 give。此时 7/13 把它送到 84=7·2²·3。执行七条源指令、十四次乘法后到达 891=11·3⁴，得到 A=0、B=4，清单中无分数可用。换成 A=0 后首次判断走零分支，两次乘法后在 33 停机。

`compare` 的每一行都是 JSON。boundary 带源文件行号与两个计数器，fraction 带实际命中分数的 1 起始序号（跳过空行及注释）、乘前整数和乘后整数。最后的 halt 同时确认了源程序与原始分数表停机。修改 .ctr 后请重新编译；比较旧表或有意重排的表会在实际轨迹上报告首次分歧。

## 停在一步，或制造一次分歧

~~~sh
python -B courier.py compare examples/transfer.ctr examples/transfer.frac --steps 1
python -B courier.py raw examples/transfer.frac 120 --micro 1
python -B courier.py raw examples/transfer.frac 156 --micro 1
python -B courier.py compare examples/self.ctr examples/self.frac --a 0 --b 1 --micro 3
python -B courier.py compare examples/transfer.ctr examples/swapped.frac
~~~

前两次 raw 单步的乘后整数分别为 156 和 84；用上一条的末值作为下一次的起点即可续走。self 的预算中断发生在中转整数 7，最后完整边界为 5。swapped 中交换了 take 的两个判断，初值 A=3 时在第二次乘法就观察到 (done,3,1)，源解释器期望 (give,2,1)。[实际分歧轨迹](evidence/mismatch.jsonl)

源指令预算、分数微步预算、状态最大二进制位数独立设置为 `--steps`、`--micro`、`--bits`，默认分别为 100、200、4096。边界恰好停机时返回成功；超限微步没有提交。起始状态必须在位数界内；位数上限允许 1–8192。退出码 0 为一致停机或成功编译，1 为发现分歧，2 为输入错误，3 为预算中止。默认输出可经 shell 重定向保存为 JSONL。预算中止只说明已检查前缀。raw 只执行重装的分数表；对照时须用与该表对应的源文件重建标签映射，首个源边界整数可从 compare 取得。

## 实现取舍与验证

编译时为每个跳转目标分配独有中转质数。INC 借新中转质数替换源标签，另乘寄存器底数；DEC 先尝试同时除标签与底数，失败时再单除标签。第二次乘法统一用目标标签替换中转质数。任何合法边界含恰好一个控制质数；中转阶段也只有一个控制质数。正因两套控制符号互异，直接跳回自身时分子与分母也不会抵消。分数列表以两倍微步换取相同的分支与自环结构。停机标签无需生成规则。

~~~
python -B evidence/v0.py
python -B -m unittest -v
python -B evidence/grid.py
~~~

V0 的目标是反驳直接自环编码。[实验预设](evidence/V0.md) 与 [原始记录](evidence/v0.txt) 显示，直接编码在停机状态 14 上仍能运行。V1 增加解析、两段跳转编译、独立除法机器、源码解释器、三个预算与跨机器比对。25 组 A,B 初值覆盖 150 个完整边界；手算所经标签和两个计数器均在测试中逐项比对。原始目标机逐个读入表，从每个初值重放到无可用分数。边界、失败、纯分数算例和独立进程重新编译见 [测试输出](evidence/tests-v1.txt)、[网格记录](evidence/grid.csv)、[正常完整演示](evidence/transfer.jsonl) 和 [中转预算演示](evidence/limit.jsonl)。

参照比较见 [SOURCES.md](SOURCES.md)。预算、输入和算例限定了可验证范围，当前材料待独立复验。

## V2 · 停机处的第一条多余分数

~~~sh
python -B courier.py compare examples/halt.ctr examples/extra.frac --a 0 --b 0
~~~

只有 HALT 的程序从 5 起步，前两条分数均不适用，第三条 1/5 可把 5 变为 1。V1 只报告目标仍能运行。V2 在 mismatch 的 pending 对象列出 rule=3、before=5、after=1、executed=false，最后完整边界仍是微步 0。此时退出 1；配合空分数表则同刻成功停机。[修复前](evidence/halt-v1.jsonl) · [修复后](evidence/halt-v2.jsonl) · [V2 回归结果](evidence/tests-v2.txt)

## V3 · 审计入口轨迹之外的规则

~~~sh
python -B courier.py audit examples/transfer.ctr examples/transfer.frac
python -B courier.py compare examples/dormant.ctr examples/dormant-mutated.frac
python -B courier.py audit examples/dormant.ctr examples/dormant-mutated.frac
python -B courier.py raw examples/dormant-mutated.frac 2016 --micro 1
~~~

audit 从装入的分数表推导每个分母的适用区间，检查所有源标签、中转标签及所有非负计数器值是否遵守本编译器的两微步约定。对照按微步进行，别的编译方案即使源指令边界等价，也可能产生反例。审计取源码重建的质数符号；入口可达性、程序终止性均在该判据范围之外。

设控制质数为 c，把已约分的分母拆为 2ⁱ3ʲr，其中 r 与 6 互质。它恰在 r 整除 c、A≥i、B≥j 时适用。按候选分母的 i、j 切分两条数轴，在 DEC 所测寄存器的轴上再加切点 1。每个矩形内，最先适用的分数恒定，源指令所要求的倍率也恒定，所以只需核对其左下角。每条轴的最后一个区间向正无穷延伸。工作量随每个控制相位的候选数和两轴切点数乘积增长。成功输出各相位的切点和总区间数，返回 0。首个反例带源行、相位、具体起点、命中规则与预期/实际后继，返回 1；null 表示该机在此停机。超大见证整数采用带 0x 前缀的十六进制字符串。

transfer 共 6 个控制相位、7 个区间。dormant 的入口立即停机，常规 compare 成功；但变异表把新分数放在了列表首行。当 dormant 标签处 A≥5 且 B≥2 时，它抢先命中。audit 给出源码第 3 行、A=5、B=2、整数 2016，额外分数送到 1，而正确的 INC B 应先送到 9504。用 raw 各重放一步得到相同两个后继。另用 80 份固定种子生成的插入规则，在可穷尽阈值范围里以独立的有理数乘法逐点对照审计判决。测试还涵盖中转阶段才触发的错误与始终被遮蔽的额外规则。[区间报告](evidence/audit-transfer.jsonl) · [反例](evidence/audit-dormant.jsonl) · [变异重放](evidence/audit-witness-actual.jsonl) · [原表重放](evidence/audit-witness-expected.jsonl) · [V3 测试](evidence/tests-v3.txt)

V3 已交候终审。首轮问题、复验版本及独立结论见 [独立评审记录](reviews/product.md)。
