# 20261202-513aa26c7a / P03 / 独立复现终审

独立复现终审，冻结提交 `82e4d3744c63ada289196be8ae8d328a8f681f84`。从该提交独立导出项目后，以普通用户 CLI 在 Linux x86_64、CPython 3.12.14 环境执行。

**声明范围内通过。** V3 提供可交换的 IEEE 十六进制夹具，并能在中点两侧精确定位出错区间。

先原样重跑 `reviews/repro-ieee.py`，V1 的 20 个输入再次全部与标准库匹配，仍有 2 个 +1 ULP、2 个 −1 ULP。用 `make_ieee_fixtures.py` 重新生成 28 行 JSONL，独立以 Python `struct` 从源分数生成 binary64、经转换 binary32、直达 binary16 与经中转 binary16 的编码。共 112 个位串逐格吻合。随后选择全新的 g=50、p=11、q=24 两种奇偶目标格（26、411），用 `relay.py locate --x` 查询中点、两侧一个 tick、同侧尾端及外侧一点。第 26 格的危险侧 +67,108,864 tick 仍 −1 ULP，再多一个 tick 归零；第 411 格符号相反，−67,108,864 为 +1 ULP，再远一个 tick 归零。10 次查询均和实际格式转换相同。

执行 `python3 -B reviews/repro-final-probe.py` 和 `python3 -B verify.py`。9 项完整回归通过。独立脚本与调查的区间端点、半精度位串、带符号 ULP 在本目录 `repro-final-probe.py` 与 `repro-final-output.txt`。编译器或库可直接消费 JSONL 检验同规格的窄化。此处只验证单个正正规区间与跨 2 进位。未测硬件浮点模式、负数、次正规、无穷、NaN 或编译器优化。
