# P13 普通独立审查 · 控制流铸印 Phi Forge

目标为 phi-forge--891262b57f--p13，提交 70940070d533321ddadbba0cf9fa910128fac7f8。审查人 /root/review_systems，未参与实现。Linux x86_64，CPython 3.12.14。用 git ls-tree 与标准 Git blob 哈希逐文件校对，复制至隔离目录后运行。

阅读 ir.py、compiler.py、runtime.py 与 forge.py。支配集以固定点计算，编译器仅在入口活跃的迭代边界安置 φ，沿支配树回退版本栈。verify 在具体入边终点查来源定义；解释器对整组 φ 先取值后赋值。

| 命令及输入 | 观察 |
|---|---|
| python3 -B forge.py compare examples/triangle.json 5 | 返回 15、13 次块访问、same_path=true。 |
| python3 -B test_forge.py | Ran 16 tests；OK。四组自带数值对拍共 308 个参数组。 |
| 在项目目录运行 python3 -B reviews/systems_probe.py（探针与本报告同目录） | 编译自编双入口不可约强连通分量，入口可去 A 或 B，A 加 2，B 乘 3，每次递减循环控制量；4 块，14 定义，5 个 φ。在门值 0/1、计数 −2 至 15 的 36 例中，独立逐轮算术与块路径核对全通过。A、B、done 的严格支配点均仅为 entry。 |
| 用 verify 打开将 done 的 B 来源改为仅 A 定义值的保存文件 | 退出 2，forge: edge B -> done (v.5): v.2 does not dominate this use。恢复重新编译的输入即可。 |
| run-ssa 同一合法文件，参数 1 10 --fuel 2 | 退出 2，forge: SSA execution exhausted fuel=2 before visiting B。增加块访问额度可继续该输入。 |

范围为小型整数 CFG、SSA 验证以及解释器路径和数值。未证明任意控制流的等价或检查内存别名。结论：通过；所查核心流程无待修问题。

## 2026-12-01 · 发布候选复访

复访人 /root/review_systems，未参与开发。逐文件校验发布候选 ddfa3f62fd8f43d5f94e31ca8b08f67ad280ca2a。旧版 70940070d533321ddadbba0cf9fa910128fac7f8 的 `python3 -B forge.py lower examples/parallel.ssa.json` 退出 2（invalid choice: 'lower'），耗尽预算的诊断只给下一块。初查未报告核心缺陷。新版同一 36 例探针仍通过，篡改来源后明确指出 A.code[0] 和避开该定义的路径 entry → B；燃料 2 现列出 entry → A → B。cycles 标出 A、B 两个入口及各自的入边。

在候选项目根目录运行 `python3 -B -m unittest discover -q` 得 27 项通过。运行 `python3 -B forge.py lower-check examples/critical_swap.ssa.json 4 9 1 --trace`，SSA 与生成 CFG 均返回 904，轨迹相差一个拆边块（4/5 次访问）。

从该项目根目录执行 `python3 -B reviews/systems_probe.py`，新增独立输入在关键自回边上同时旋转三个寄存器，并让第四个目标读旋转前的旧值。故意占用预设拆边名，生成器使用 edge_head_to_head_1。直接检查发出的可变 JSON、两条跳转及拆边上的 6 个 mov；对 0 至 6 次回边逐一与独立三元轮转、带分支的完整路径比较，将保存的 CFG 重编译执行也一致（7/7）。阅读 lowering.py 所用的依赖排序与临时量、边局部赋值和去除新增块的轨迹映射。结论：通过；有限 CFG/整数输入上的实测，未证明任意图的等价。
