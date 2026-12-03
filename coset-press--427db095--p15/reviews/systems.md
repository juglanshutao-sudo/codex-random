# P15 独立系统评审

## V1 · 9bfea248147f9949837f8fd29b964bf2a9ce3f4c

2026-12-03 UTC，Python 3.12.14。项目目录对基线的 git diff 为空。将提交树内 30 个文件复制到临时目录，逐一计算 Git blob 哈希匹配后运行。阅读 README、REFERENCES、evidence/protocol、model.py、press.py、certificate.py、oracle.py 与测试。实际打开三角群 DOT 渲染，图上可顺着标为 t、s、t 的箭头返回双圈 1。查 SymPy 1.14 文档 CosetTable 及 Coset Enumeration，核对生成元/逆元相邻列、右乘方向、中间行预算与枚举策略。[SymPy 官方文档](https://docs.sympy.org/latest/modules/combinatorics/fp_groups.html#coset-enumeration-the-todd-coxeter-algorithm)

| 从 CLI 或参考程序实际执行 | 观察 |
|---|---|
| `python -B -m unittest -v test_press`；`python -B demo.py ../demo`；`python -B evidence/v0.py` | 9 项通过，demo 的 triangle、regular、square、sympy-s4 指数 3、6、4、24，partial 未决。SymPy 1.14.0 两策略各返回 3 和 6；只查逆元和关系的伪单行表能通过 V0 弱校验。 |
| `press.py build examples/triangle.pres --out ../tri.json --dot ../tri.dot`；show、trace --start 9 --count 2、replay --step 9 和 --step 10、walk tst；再以 --subgroup 空列表构建并 verify | 右陪集表 3 行。第 9 步 7=1，原号 1 的 T 指向 [4,6]；第 10 步由同列冲突合并 6=4 后指向 [4]。tst 路线 1→2→3→1，成员为 true。平凡子群得 6 行、25 个事件、16 个分配行。 |
| `press.py build examples/free.pres --limit 4 --out ../partial.json`，walk XX、walk xX | 分配 4 行，index=null，首个空格是第 3 行 X。XX 在第 2 字母停止，成员未知。xX 到 1，成员为 true。 |

### 自造非交换输入

设正五边形对称群 D₅，输入如下。取 H=〈f〉，每个右陪集记为 H rᵏ。右乘 r 使 k 加 1，右乘 R 减 1，右乘 f 或 F 使 k 变为 −k，均模 5。这一对照只读导出 JSON，无需作者的置换 oracle。

```text
generators r f
relator rrrrr
relator ff
relator rfrf
subgroup f
```

运行 build、verify，获得指数 5，24 个事件、15 个已分配行。沿 r 发现行 1–5 分别对应 k=0–4。逐格比较全部 20 项，再枚举 rRfF 上长度 0–5 的 1,365 个词，全部终点等于上述手算模 5 作用。CLI 的 rf 到第 5 行，成员 false，rfr 返回第 1 行，成员 true。空子群得到指数 10、41 事件、26 个分配行。把首个定义事件的新编号改为 17，verify 退出 2 并指出第 1 步无效。

### 双输出构建失败却已覆盖归档

先按示例生成 tri.json，再复制为 protected.json（SHA-256 为 7e1af0895948d0a6d37560f564a167aa823b0d8053404e8ead77ff5c4105ed78，指数 3）。在不存在 missing 父目录时执行以下命令：

```sh
python -B press.py build examples/triangle.pres --subgroup --out ../protected.json --dot ../missing/x.dot
```

命令报告 No such file or directory，退出 2；protected.json 已被新表覆盖，SHA-256 变为 a3a25855ed19caa5fc08dc6e077b8b55380704cb5bc1d4412cc790b7f0073838，指数变成 6。press.py 先直接覆盖归档，再尝试写 DOT。在讲义目录中重复导出，路径拼错即可丢失原实验归档。验收判据为同一输入和故障路径下原文件哈希不变，无残留新图；目标可写时 JSON 和 DOT 对应同一次构建。数学结论仅适用于有闭合和证书的表，partial 的成员判定遵守已证明的基点路径边界。尚需在修正版本复核该失败路径。
