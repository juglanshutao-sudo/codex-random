# Horner Witness

用精确有理数核对多项式求值中丢掉的有效数字。输入点靠近重根时，展开式里几个很大的中间项最后可能只剩一个极小的值。这个实验在相同的二进制输入上逐步重放普通 Horner 法和一次补偿 Horner 法，再检查符号、相对误差以及最终舍入。

**预先登记的联合假设被反驳。** 在主条件区间内，183/209 个样本同时满足绝对误差至少缩小 100 倍且补偿后相对误差小于百万分之一，超过预设的 80%。其余 26 个样本的普通 Horner 已经精确，按约定得零分。但完整主网格的 480 个样本中，160 位十进制 Horner 有 9 个在最后转换为 binary64 时选到了相邻的另一个浮点数。约定要求这个数为零。[原始方案](PROTOCOL.md) · [分组结果](evidence/report.md) · [全部 1,444 条记录](evidence/cases.csv)

![480 个主样本的相对误差随条件数上升，阴影区为登记的条件区间，底行标记精确结果。重合点可能遮挡。](evidence/cancellation.png)

## 复现

需要 Python 3.10+ 和舍入到最接近值的 IEEE binary64。在项目目录运行以下命令。核心实验仅使用标准库，所有浮点乘法和加法分别执行。

```sh
python3 -B -m unittest -v
python3 -B witness.py sweep --out /tmp/horner-replay
diff evidence/cases.csv /tmp/horner-replay/cases.csv
diff evidence/summary.json /tmp/horner-replay/summary.json
diff evidence/report.md /tmp/horner-replay/report.md
python3 -B witness.py trace main-n10-plus-m23-k12
python3 -B witness.py trace main-n13-plus-m17-k14
```

CSV 的第一列列出所有可重放的案例 ID。扫点命令会在指定目录生成或覆盖三个同名证据文件。可选作图使用 Matplotlib，已用 3.10.8 验证。

```sh
python3 figure.py evidence/cases.csv /tmp/horner-cancellation.png
```

## 从一个案例读起

在第一个案例中，恰好可表示的输入为 1 + 23/4096。多项式 (x−1)¹⁰ 的精确值约为 3.116584314×10⁻²³。普通 Horner 返回 −4.440892099×10⁻¹⁶，连符号也丢失了。补偿将相对误差降为 3.23×10⁻¹⁰。这个案例在主条件区间之外。查看 JSON 的最后一层，可以看到普通求值到达的值，以及在最后一次加法中用来抵消误差的校正量。[逐步重放](evidence/trace.json)

第二个案例展示参考计算本身的局限。17¹³ = 9904578032905937 是一个 54 位的奇整数。按 2 的幂缩放后，该值恰好落在两个相邻 binary64 数之间。精确的就近偶数舍入选尾数末位为 8 的邻点，先经过有限精度十进制计算再转换的结果选尾数末位为 9 的邻点。九个主网格反例均属于 n=13、m=17；移位控制另有两个。CSV 中的十六进制表示、精确分数和相邻点中点标志可以逐行复核。[舍入反例](evidence/midpoint.json)

## 实验设计与数据

主族 (x−1)ⁿ 使用 n ∈ {4,7,10,13}，x = 1 ± m·2⁻ᵏ，m ∈ {17,23,29,31}，k 从 8 到 22。条件数 κ 由系数绝对值多项式在 |x| 处的值除以 |p(x)| 给出，精确比较 10⁸ ≤ κ ≤ 10²⁴。两个独立的精确表达式（因式和展开式）在全部样本上逐项核对。Ordinary 与 compensated 接收相同的降幂整数系数和二进制浮点输入。每一步 TwoProduct 和 TwoSum 分离舍入结果与局部残差，第二条 Horner 递推累积残差，最后把校正量加回普通结果。

另有三类控制。移位族 (x−2)ⁿ(x+3) 将相同偏移放在 2 附近，实际次数 n+1；正系数族 (x+1)ⁿ 沿用主网格 x；四个精确根 x=1 的相对误差和条件数留空。移位族在相同条件区间内有 198/198 个样本达标，在严重病态区间，补偿的符号失败反而有 141/266，普通法有 133/266。这些频率描述固定的结构化网格，没有随机抽样的推断含义。

| 字段 | 解释 |
|---|---|
| x_hex、coefficients_desc、truth | 精确输入的浮点十六进制、降幂整数系数、因式计算的精确分数 |
| kappa_exact、band、in_primary | 精确条件数、三个有限条件区间或未定义、主终点是否入组 |
| ordinary、compensated、decimal160 | 两个 binary64 结果和有限精度十进制结果 |
| correct_hex、decimal_hex、mismatch_at_midpoint | 正确舍入与十进制结果的 binary64 表示，错位是否恰在两相邻浮点数中点 |
| plain_abs_error、comp_abs_error、plain_rel_error、comp_rel_error | 以精确分数计算的绝对和相对误差，以浮点显示 |
| qualifies、equal_errors、ordinary_exact | 用精确误差判断的终点条件、误差平局及普通法是否精确 |
| plain_sign_failure、comp_sign_failure | 计算结果与真实结果的符号是否不同，其中零是独立状态 |

## 来源、范围与许可

方法和参照见[协议中的四项比较](PROTOCOL.md)。NumPy 和 mpmath 的文档分别用于确认普通 Horner 的惯例和可变精度基线；实际运行的比较器是本项目的 Python 实现。这里仅试验有限范围内的正常数输入，未测下溢、溢出、速度、硬件 FMA 或非二进制浮点。移位族仍有重根，结果无法代表任意多项式。实验网格、代码、图和表均由本项目生成，采用 [MIT 许可](LICENSE)。[阶段记录](STAGES.md)

### 复现边界与精度扫描

Graillat、Langlois 和 Louvet 论文第 5.2 节已在 1 附近用展开的 (x−1)ⁿ 观察条件数与误差。本项目复现该问题，增加锁定的二进有理数网格、零误差并列的明确规则，以及对十进制中点双重舍入的审计。V2 在计算结论前核对每行身份、族、次数和浮点输入，移除失败样本或用重复样本补齐行数都会报错。V3 新增事后精度诊断，运行 `python -B witness.py precision` 可得到每一例不匹配的编号。80、100、160、200、250、320、400 位精度下分别有 32、10、9、6、3、0、0 个不匹配。原先预注册的 160 位联合判据仍被反驳。[精度扫描](evidence/precision.json)

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P03-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
