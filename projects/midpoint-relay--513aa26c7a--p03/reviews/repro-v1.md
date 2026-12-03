# 20261202-513aa26c7a / P03 / 复现与反例 v1

独立复现审查。受审提交 `b7515a0366e89f82a64a05946209811707f7242f`，从该提交以 git archive 导出项目到独立目录。Linux x86_64，CPython 3.12.14。下列命令从该版项目根执行，reviews 内文件为本次独立取样。

## 独立格式转换核验

在 Python 标准库 `struct.pack/unpack` 的 IEEE binary32、binary16 格式上重做真实格式窄化。选 g=48、q=24、p=11，4 个目标格涵盖最低、最高及两类下邻数奇偶。在每格中点两侧按源 tick 偏移 −2²⁵、−1、0、1、2²⁵，得到 20 个输入。先断言每个源分数都恰能用 binary64 表示。探针逐例通过公开 CLI 跟踪，并比较直接半精度结果、单精度中间值、再转半精度结果与带符号 ULP；不导入项目内部函数。

```sh
python3 -B reviews/repro-ieee.py
python3 -B relay.py scan --grid-bits 9 --q 6 --p 5 --check
python3 -B verify.py
```

20 个输入与独立库的最近偶数转换均逐项相符，含 2 个 +1 ULP、2 个 −1 ULP；项目向奇路径的 20 个最终结果均与直达相等。最高格中 `562812514467839/281474976710656` 直接结果 0x1.ffcp+0，先到 binary32 再到 binary16 结果 0x1p+1，验到了跨区间进位。新 g=9 对照给出 nearest 112/512、odd 240/512，最短数分别为 133/128、67/64。作者验证脚本一并运行。原始的十六进制输出见 `repro-ieee.txt`，探针见 `repro-ieee.py`。本次外部基准覆盖 nearest；`struct` 不提供 odd，odd 只与已知预期比较。

**通过范围与深化**。冻版 `rounding.rounding_step/scan`、`relay.py trace/scan` 在上述规格与实例均通过。实验报告内的全矩阵为小位宽，对编译器回归使用者，尚可附带可直接消费的 binary32→binary16 样例，并验证位级导出。验收可复用本探针中成对奇偶、上端进位与精确中点作为独立固定夹具，且分别明确直达、经单精度结果的 IEEE 位串。此建议用于扩展实用性；本轮未发现既有模型计算错误。
