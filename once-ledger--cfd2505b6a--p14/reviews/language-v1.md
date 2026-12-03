# P14 V1 独立使用评审 · 只交一次

任务 20261202-cfd2505b6a / P14。评审者 review_language，未参与项目实现。冻结提交 `5087460fb60aecc3fccd624b31d42e0dfde6e226`。Linux 6.18.64 x86_64，CPython 3.12.14。通过 `git archive 提交:项目目录` 将冻结树单独展开后运行。独立用例均从文件经 CLI 进入。

## 读者自己交一份证明

我给一件包裹装入一张票和一个单位，另配一张只能用一次的签发许可，要求交付可复用的营业事实和一份收据。

```text
linear crate : (Ticket * 1);
linear pass : Ticket -o Receipt;
keep open : Open;
goal Open * Receipt;
proof (split crate ticket stub (drop1 stub (pair open (app pass ticket))));
```

`check` 返回 0，树根显示 `*-E  [crate, pass] ⊢ (Open * Receipt)`；两个局部名均在拆包范围内核销。单独执行 `verify.py` 得到 `VERIFIED proof d43ea86601396a2c8f0eb672d4809e343f75301f87493df77170bbbaec3d23d3`。删除手写项、重排声明并增加注释后，旧证书仍重验通过。交换目标张量两侧则拒绝。另把仅有 `verify.py files.py syntax.py kernel.py` 的目录当作完整核验环境，成功重放配套的 counter 证明和 refuted 反证。

## 可重放的失败和边界

```sh
python3 reviews/language-proof-replay.py .
python3 -m unittest discover -s tests -v
python3 experiment.py > /tmp/p14-observed.json
diff -u evidence/experiment.json /tmp/p14-observed.json
```

附件在临时目录写输入，最后输出 `PASS`。原测试 12 项通过，整份实验 JSON 相同。主要独立结果如下。

| 输入或修改 | 实际结果 |
|---|---|
| `proof (pair x x);` | 退出 2，分别给出第二行的 13、15 列及 root.0 / root.1 |
| 未声明名字、弃置根库存、弃置局部参数、split 两个同名局部、缺右括号 | 均退出 2；能够区分词法位置、作用域和使用次数 |
| 篡改一个子节点的 linear、把票换成第二次使用许可、重复 kind 键、数组根、截断 JSON | 各退出 2；证明项篡改还报告许可被消费的两处 |
| production 的工作界从 4 调回 18000 | 前者三个子目标加一次分割，退出 3；后者 7157 加 7056，退出 0 并可重验 |
| `goal 1;`，深度 0、工作界 1 | 访问一次，证明为 unit |
| 深度 65 或工作界 0 | 退出 2 |
| `linear missing : A -o B; goal B;`，深度 0、工作界 1 | 搜索零步即核出 A 库存 −1、目标 0，退出 1；重验通过。把目标权重换成 JSON false 后退出 2 |
| 失败时复用现有输出路径，另试输出路径等于源文件 | 退出 2/3 的错误和未知保全原证书 SHA-256；自覆盖被拒且源字节不变 |

## 结论与修订请求

这组证据支持手写证明、自动找证、有见证的反证、不确定结果及脱离求解器的复验。命名叶子的使用位置足以解释同型资源的归属。与引用的线性逻辑工作相比，实际检验范围为本语言的乘法片段、持久声明与所列样本。有限预算及指数分割可直接从制造题的计数看出。

建议改进实际终端中的旧文件提示。一次成功用 `-o desk.json` 输出后，另一命令用同一路径且预算耗尽，终端只显示 `UNKNOWN ...`；已有证书字节仍在。读者交作业时可能把它误作本次输出。README 已解释这个规则，建议在给出 `-o` 的失败/未知分支也打印本次没有写该路径以及已有文件是否保留；保留现有退出码和文件保全行为。可用附件将同一定理的预算从正常值降到 4 复验。
