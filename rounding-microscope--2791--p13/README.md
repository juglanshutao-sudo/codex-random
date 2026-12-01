# 舍入显微镜

输入 `1.125` 时，E5M2 两侧的数是 1 和 1.25。位型末位为偶数的是 1。把输入改为 `1.125000000000000000000000000000000001`，结果变成 1.25。本工具把十进制原文读成分数，展示造成这一步变化的商、余数、相邻位型与误差，适合数值课程中逐例复算。

## 运行

在项目目录用 Python 3.12 运行，依赖均为标准库。实测为 CPython 3.12.14。

```sh
python3 microscope.py --mode all encode 1.125
python3 microscope.py decode 0x80
python3 microscope.py --json calc div 2 3
python3 microscope.py --mode all encode -- -1/131072
python3 microscope.py --format toy4 calc mul 0b0011 0b0101
python3 run_lessons.py
sh verify.sh
```

全局选项写在子命令前。`encode` 接受十进制、科学记数法、整数分数、带符号的零、inf、nan。有限文本最多 256 个字符，十进制指数绝对值上限 512。`decode` 接受 0x 十六进制、0b 二进制或全宽二进制串。`calc` 的 add、sub、mul、div 对十进制操作数先按所选模式编码，再对已存储的数进行精确运算并舍入一次；用 0x 或 0b 前缀可直接指定位型。负分数、负指数记法或 -inf 参数之前可用 `--` 结束选项，如 `calc -- div 1 -inf`。`--mode all` 为每种模式重新编码两个输入。要隔离最后一步舍入的影响，应提供原始位。

## 读一张证书

| 字段 | 读法 |
|---|---|
| exact、result | 运算的精确值与存储值；result 分开列出符号、偏置指数、尾数字段、位型与数类 |
| bracket | 按实数次序排列的下、上候选；精确可表示时两者相同，超出最大有限值时一端为无穷 |
| grid | 绝对值除以 unit 得 quotient + remainder/denominator；increment 表示对幅度的整数商加一 |
| tie、half_on_grid | tie 指两个候选间的决策中点；half_on_grid 包含越界后无限指数格上的中点 |
| error | 存储值减精确值的有符号分数；无限与 NaN 用 null |
| overflow、beyond_finite_range | 前者判断按无限指数范围舍入后是否超限，后者判断精确输入幅度是否已经大于最大有限数 |
| tiny_inexact_after | 有限精确输入舍入不精确，且存储结果为次正规或零 |
| reason | 输入为无穷、NaN 或特殊算术时，给出选定结果的原因 |

`even` 取最近值，中点选最低位为偶数的候选。`zero` 朝零，`up` 朝正无穷，`down` 朝负无穷。遇到 61440 时，有限端为 57344，下一指数区间首个虚拟格点为 65536，二者相距 8192。前者的尾数最低位为 1，因此 even 选择虚拟格点并输出正无穷；zero 输出 57344，误差为 −4096。虚拟格点仅用于判定，与无穷之间的距离无关。[四种模式的完整现场输出](evidence/top-midpoint.json)

## 格式约定

| 格式 | 位宽（符号/指数/尾数） | 偏置 | 最小步长 | 最大有限数 |
|---|---|---:|---:|---:|
| e5m2 | 1/5/2 | 15 | 1/65536 | 57344 |
| toy4 | 1/2/1 | 1 | 1/2 | 3 |

两种格式均用指数全 1 表示无穷及 NaN，保留有符号零。正规值按有效数 `1 + 尾数/2^m` 计算；指数全零时隐含位为 0，有效指数取 `1 − bias`。decode 保留 NaN 原始字段；运算将 NaN 归一为正号且尾数最高位为 1 的编码，无 signaling、payload 传播或陷阱。解码的 neighbors 给出数值上严格较小和较大的相邻数，两种零的数值邻居相同。

e5m2 的位布局采用 OCP OFP8 E5M2。OCP 对来自较宽格式的转换规定 SAT/NONSAT 两种路径，此工具选用无饱和的教学模型，输入还允许任意精确分数。四则运算语义和 tiny 指示由本工具定义。toy4 为可完全穷举的教学格式，与 OCP MX 的 E2M1 编码有别。这里没有实现 OCP E4M3、IEEE 754 全部操作、异常环境或互操作认证。

## 参照与依据

2026-12-01 阅读并逐项对照：

- OCP OFP8 1.1 §5.1 表 2 给出 E5M2 最大有限数、无穷、NaN 和双零布局。§5.2 与附录 A 对应 61440 的最近偶数临界点，将其纳入端到端样例。[OCP OFP8 1.1](https://www.opencompute.org/documents/ocp-8-bit-floating-point-specification-ofp8-revision-1-1-final-pdf/)
- ONNX 的 E5M2 对照表给出 2⁻¹⁶ 最小正值，并区分无负零的 FNUZ 变体。由此固定 decode 0x80 的结果。[ONNX Float stored in 8 bits](https://onnx.ai/onnx/technical/float8.html)
- Berkeley SoftFloat 3e §6.1、6.2 将舍入方向和微小量检测时点分开。这里把四种方向作为实验变量，并显式标记舍入后的微小且不精确事件。[SoftFloat 3e](https://www.jhauser.us/arithmetic/SoftFloat-3/doc/SoftFloat.html)
- Python 的 Fraction 文档解释字符串和二进制浮点构造器可能产生不同分数。V0 用一对相差极小的十进制文本重现了跨中点误判。[Python fractions](https://docs.python.org/3/library/fractions.html)

## 迭代与复验

V0 用 `python3 probe.py` 检查输入先经过 binary64、负零经 Fraction 解析、最大有限数外的最近判决三项假设。长尾样例的 binary64 中间值落在中点，精确输入落在上侧。保留了[探查输出](evidence/probe.txt)和[实现前的测试输出](evidence/v0-red.txt)。

V1 以整数商余生成编码、精确分数做中间算术，提供位级解码、邻值、CLI 比较与 JSON 证书。首轮边界测试发现零使用普通指数估计导致负零位型错误，改为明确选择最小正规指数。[修正前输出](evidence/pre-fix.txt)

`sh verify.sh` 检查手算回归、独立码表与 19 条命令行样例。码表从零连续累加精确间距，逐个构造数值与虚拟上界；二分取邻居后按距离与最低位排序。toy4 的 16×16 对原始字覆盖四种操作与四种舍入方式，包含无穷、双零和所有 NaN；特殊运算由 Python Decimal 交叉裁决，有限非零算术由 Fraction 求值。E5M2 检查所有 256 字及 2,976 个四分之一／中点／四分之三格探针，未对全部 E5M2 二元操作数做穷举。两实现共享 Python 标准库的精确算术，验证范围限于本教学模型。[实际测试输出](evidence/v1-verify.txt) · [带预期位型的教学样例](examples/lessons.csv)

所有测试样本、代码和证书均由本项目生成；运行与复验无需联网、数据下载或外部服务。

## 追溯一次运算的总误差

```sh
python3 microscope.py --mode all calc sub 1.125 1
python3 microscope.py --json calc mul 1.3 1.3
python3 microscope.py calc -- div 1 -inf
python3 budget_oracle.py --cases
```

取原输入的理想值运算为 A，取已编码操作数做精确运算为 B，最后存储结果为 C。证书中的 `budget.input_delta` 等于 B−A，`rounding_delta` 等于 C−B，`total` 等于 C−A。每一项都保留精确有理数；当三个值均有限时两项贡献恰好加为总差。若输入为原始位，按其解码值建立 A。以下四例采用最近偶数舍入。

| 运算 | A：输入原文 | B：已存操作数 | C：最终值 | 输入贡献 | 末次贡献 | 总差 |
|---|---:|---:|---:|---:|---:|---:|
| 1.125 − 1 | 1/8 | 0 | 0 | −1/8 | 0 | −1/8 |
| 2 ÷ 3 | 2/3 | 2/3 | 5/8 | 0 | −1/24 | −1/24 |
| 1.3 × 1.3 | 169/100 | 25/16 | 3/2 | −51/400 | −1/16 | −19/100 |
| 1.375 + 0.125 | 3/2 | 13/8 | 3/2 | 1/8 | −1/8 | 0 |

最后一例中的两次误差正好抵消。第四列在 JSON 中保留有符号零，误差按实数相减，零的符号由结果位型另行记录。`status=partial` 表示存在无法计算的实数差；对应项为 null，`reason` 说明中断位置。例如 `1 ÷ 100000` 的 even 模式把分母编码为无穷，最终得到 0；理想值和最终值仍然有限，所以总差 −1/100000 仍可求出。[24 条完整对照](evidence/stage-errors.csv)

### 评审后的两轮变更

V2 回应 P07 的分母无穷反例。原证书给 `1 ÷ −inf` 一张普通零舍入的 grid；现将规则标为 `infinite-divisor`，输出负零 0x80，候选、格与局部误差均为 null。零分子及非零分子、两个符号和四个舍入方向共 32 种组合得到验证。复核命令为 `python3 microscope.py --json calc -- div 1 -inf`。[原始反例](evidence/review-before.json) · [修正后](evidence/review-after.json) · [V2 回归](evidence/v2-verify.txt)

V3 回应总误差说明的差距。对照 `1.125 − 1`，原版的四种模式局部误差都是 0；新版还能读出 even、zero、down 的总差均为 −1/8，up 为 +1/8。[改动前](evidence/budget-before.txt) · [改动后](evidence/budget-after.txt)

另作独立裁决时，验证器用码表枚举结果决定两个输入的量化扰动 dx、dy。乘法的输入贡献按 x·dy + y·dx + dx·dy 计算，除法在两个分母均非零时按 (y·dx − x·dy)/(y·(y+dy)) 计算。两种格式各检查 16×16 对原文、四种运算、四种舍入模式，共 8,192 项；含 6,726 项完整分解。另保留 P07 的 binary16 位移对照，穷举 65,536 个源字到 E5M2 的最近偶数编码。命令 `sh verify.sh` 同时检查 CLI、数值边界和两类独立裁决。这些计数覆盖所列有限样本与 binary16 转换范围；设备运算和任意十进制输入仍超出穷举范围。[V3 实测原始输出](evidence/v3-verify.txt)

数据与示例为本项目原创生成，第三方规范与文档仅作链接引用，未捆绑外部数据、代码或素材，也未为仓库另行声明分发许可。

[独立审查、冻结源码与最终复验](reviews/README.md)
