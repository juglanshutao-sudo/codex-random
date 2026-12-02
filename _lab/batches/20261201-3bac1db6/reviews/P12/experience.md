# P12 Fault Choir 独立使用评审

独立代理 `/root/engineering`，未参与实现。2026-12-02 从 `git archive 828de918efbddf094ed85e8a78c4c9fe55ed9947` 解出独立副本，以 Linux x86_64、CPython 3.12.14 审查解析器、位并行仿真、向量覆盖、见证、重放和文档。该提交通过评审。

## 公开样例和重放

```sh
python3 -B -m unittest discover -s tests -v
python3 -B evidence/compare.py
python3 -B choir.py examples/mux.bench examples/seed.vec --pair s/0 healthy --format json
python3 -B choir.py examples/mux.bench examples/seed.vec --budget 1 --pair s/0 healthy
python3 -B choir.py examples/mux.bench examples/seed.vec --format vectors > /tmp/selected.vec
python3 -B choir.py examples/mux.bench /tmp/selected.vec --budget 0 --format json
python3 -B choir.py examples/taps.bench examples/zeros.vec --pair tapA/1 tapB/1
```

10 项测试通过。含 pair 参数的发现报告与 evidence/mux.json 逐字段相同。初始 61 对并列假设在 8/8 输入完全枚举后剩 7 对，导出批次为 `000 001 110 101 010 100`。以预算零重开导出文件，初始类和全响应矩阵与发现阶段的最终结果逐项相等。证据中的有界文本、双输出文本及压缩比较文本亦能复现。双输出例中 `tapA/1` 与 `tapB/1` 在 `00` 的输出为 `10`、`01`，两者的故障检测位均为 1。

## 独立全加器

另写一份三输入两输出网表，输入声明依次为 a、b、c，输出依次为 q、k，门声明按以下顺序输入。种子文件故意重复 `000`。运行 `python3 -B choir.py adder.bench adder.vec --pair c/0 healthy --format json`，另加 `--budget 1` 核对有界情况。

```text
k = OR(g,m)
q = XOR(h,c)
h = XOR(a,b)
g = AND(a,b)
m = AND(h,c)
```

以独立的标量方程对每个信号强制常量，计算 8 个输入 × 17 个假设的响应。核对批次中所有响应字和检测位，并从完整真值表计算全部 136 对假设的可区分关系。种子上有 49 对并列。全枚举后剩 3 对，CLI 选择 `000 011 110 001`。独立枚举其余七向量的子集得最少需新增 3 个，所有并列类成员均与 CLI 一致。

`011` 是一条可手验的见证：健康电路的 0+1+1 输出和位 0、进位 1，若 c 固定为零则和位 1、进位 0。CLI 按请求顺序报告 `10`、`01`。预算 1 时仅测试 `000`，同一对标为 `unresolved`。输入单字符 `0` 返回 2 并指出第 1 行应为三位。

## 使用范围与结论

塔林理工教材要求从故障字典中找匹配假设，再选择可提高区分度的测试。Auburn 学位论文摘要明确区分同一输入上不同输出引脚产生的响应。这些材料能支持课堂工作流和保留输出字的设计动机。两个例子的实际运行展示了相应行为。缺乏硬件、延迟和多重故障测量；大型候选池的贪心解只保证保留已探索的成对区分关系。手工生成的电路及公开样例均未发现影响交付的缺陷。[塔林理工教材](https://pld.ttu.ee/diagnostika/theory/faultdiagnosis.html) · [Auburn 学位论文摘要](https://etd.auburn.edu/handle/10415/1257)
