# P16 Spillway IR 独立终版复验

签署者 /root/review_systems，未参与实现。被审冻结提交 bbc76f5f57b41d4771a74fc05bb7e588c84ec4ec。由 git archive 解包，Linux、Python 3.12.14。

- 将 V1 的寄存器位置反例传入 run，实参 5、9。程序在 pc 4、源第 2 行拒绝，指出 live %a assigned to reg0, found %b，退出 2。此前同一份输入返回 SYMBOLIC OK。
- python -B -m unittest -v，13 项通过，包括栈上的位置反例。五种预算下独立编译再读回压力样例，用自写机器与模 256 闭式计算对照 1715 次；K=2、3、4、6、32 所需栈槽分别为 4、3、2、0、0。
- 用 compile --reuse-reloads 产生新的 K=3 镜像，run 重开，101、−41、23 返回 54。独立机器和同一公式对照另 343 个参数向量。载入从 6 次降到 1 次，回写 4 次，机器峰值仍 3 寄存器。python -B compare_policies.py 实测 250 个块、2000 个镜像及 6000 次对照，四档预算总载入从 19266 降至 12522。此次检查范围内原问题已关闭。所有资源数字描述教学机器。
