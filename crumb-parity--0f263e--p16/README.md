# 分糕见证册

三位食客对同一块蛋糕各有偏好。给每人写一行密度，从第一次切分跟到余料分完，最后逐行读出每个人眼中的三个餐盘。程序使用 Python 3.9+ 标准库，可离线运行。

## 重演一次分配

在项目目录运行：

```sh
python3 cake.py divide examples/workshop.json -o /tmp/workshop.cert.json
python3 cake.py verify examples/workshop.json /tmp/workshop.cert.json
python3 cake.py replay examples/workshop.json /tmp/workshop.cert.json
python3 cake.py replay examples/workshop.json /tmp/workshop.cert.json --step 7
```

示例中，A 把蛋糕等宽切三份。B 对三份的估值依次是 2、1、1/3。B 把第一份修剪至坐标 1/6，交给 C 先选。C 取走修剪过的主块，于是 B 把余料切成对自己等值的三段；第七步轮到 C，三段都值 1/3，C 依输入的平局偏好选第三段。最后，B 给自己的餐盘和 C 的餐盘都打 4/3 分，两者并列。

| 观察者 | A 的餐盘 | B 的餐盘 | C 的餐盘 |
|---|---:|---:|---:|
| A | **7/18** | 7/18 | 2/9 |
| B | 2/3 | **4/3** | 4/3 |
| C | 2/3 | 2/3 | **4/3** |

把 C 的密度改成 [0,8,1] 试一次。C 会选第二主块，B 必须拿修剪主块。此时切余料的人变成 C，余料对 C 价值为零，所以等宽切分。现成输入见 [zero-tail.json](examples/zero-tail.json)。也可用 [tied-main.json](examples/tied-main.json) 观察无需修剪的五步分配。[原始示例](examples/workshop.json) · [完整证书](examples/workshop.cert.json) · [逐步记录](evidence/workshop.txt)

## 输入与证书

- `bounds` 从 0 严格递增至 1。三人共用边界；个人的密度变化位置可先合并为一组边界。
- `density` 必须有 A、B、C 三行。每行在每段给出一个非负密度。单段价值等于密度乘长度，数值不用归一化。整数可直接写；小数与分数写为字符串，例如 `"0.2"` 和 `"1/5"`。
- 可选的 `tie_order` 分人设置。每人的 `main`、`tail` 是 1、2、3 的排列，靠前表示两者等值时优先选。缺省顺序为 [1,2,3]。M1–M3 与 T1–T3 均按原坐标从左到右编号。强制领取优先于平局偏好。
- `divide` 默认向标准输出写 JSON，可用 `-o` 存盘。证书包括标准化输入的 SHA-256、每次切割或选择、精确的区间所有权、九项原始估值。`replay --step N` 从 1 开始编号，先验证整个文件再展示指定步骤。错误返回码为 2。

## 协议为何成立

A 首先将整个蛋糕按自己的价值平分成三份。在 B 看来，若有两块并列最高，C、B、A 顺序选择即可。若最高块唯一，则 B 留下与次高块等值的前缀，余料暂置。C 先选；若 C 跳过修剪块，B 必须接下。无论哪种情形，A 最后总能拿到最初自己切出的完整三分之一。此时每个人都拿到了自认并列最好的主块。

设 T 持有修剪主块，D 是 B、C 中的另一人。D 将余料按自己的估值三等分，依次由 T、A、D 取走。T 有优先权，D 认为三份等值，A 可在 D 之前选择。A 即使把全部余料都送给 T，T 也只是重组成 A 最初切出的一个完整主块。这个观察解决了 A 对先选余料者 T 的比较。

估值必须非负、无原子、可加，各人按输入如实计算。这里只核验三位固定角色的一个执行。份额可能由两个分开的区间组成，输入仅表达有理数分段常密度，不推断真实偏好或策略激励。切目标在零密度区间有多个解时，统一取最左有效位置。整段对切分者零价值时，按几何长度平分。保留前缀的目标值为零时可能出现空主块；其编号和选择仍进入记录。相邻区间可以共用无价值端点。

## 复核与出处

```sh
python3 evidence/v0_probe.py
python3 -B -m unittest -v
sha256sum -c evidence/v3.sha256
```

生产者逐段累积求刀位。验证器用端点累计积分之差核算目标，并检查刀位左侧是否存在正密度，以复核最左选择；覆盖、逐次合法选择和九项比较分别检查。测试还在原始边界与成品区间端点的共同细分上取中点，独立核对所有权和值。

自编示例、测试和程序采用 [MIT 许可](LICENSE)，无第三方运行依赖。算法出处、相近工具比较、实验边界和阶段记录见 [研究笔记](RESEARCH.md) 与 [阶段记录](STAGES.md)。

## 为什么 A 更喜欢 C 的余料，仍愿意保留自己的餐盘？

```sh
python3 cake.py why examples/cutter-advantage.json examples/cutter-advantage.cert.json A C
python3 cake.py why examples/cutter-advantage.json examples/cutter-advantage.cert.json A C --json
```

前一个人给两个餐盘打分。对照示例中，A 看自己的余料值 1/27，C 的值 5/54；这一项落后 1/18。A 的主块值 1/3，C 的只有 1/6，合计 A 仍多得 1/9。把所有余料都放到 C 的主块上，便精确还原 A 初切的一份，价值 1/3。这是 A 对修剪主块持有者的保证。

将最后两个参数换成 B C，验证器会解释 B 亲自等分余料的依据。用 C B 可以看到先选余料者的保证。任何两个不同角色均可比较；结果含分项差、总差、支撑的协议步骤和适用的证明理由。命令先审完整证书。可用 `--json` 导出给定输入与有向人物对的数值见证。[分项见证](evidence/cutter-proof.txt) · [可复算 JSON](evidence/cutter-proof.json)

[独立终验与受审提交](reviews/accepted.md)
