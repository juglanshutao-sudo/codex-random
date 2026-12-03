# 阶段记录

## V0 · 定义能推翻实现的见证

先写 [协议](../experiments/protocol.md)，再实际运行：

```bash
python3 -B experiments/probe.py
```

V0 使用直接的字符指针沿括号配对行走，在线性和轴向模式下分别记录邻居，没有通用文法 CLI。[原始输出](../evidence/v0.json) 包含两个手选公理所有位置与信号序列。A[B]C 的 B 在线性模式下看到 C，在轴向模式下到达枝尖。单步信号依次产生 XAAA、XXAA、XXXA、XXXX。V0 还缺少独立树模型、正式规则输入和新代区间归属。

## V1 · 解释整次改写

```bash
python3 -B verify.py
python3 -B axial.py inspect examples/siblings.json --at 5 --json
python3 -B axial.py replay evidence/signal-replay.json
```

输入、检错、邻接索引、顺序优先的双侧旧上下文、同步改写、可搬运的回放、逐字符账本和详细位置查询均可通过正式 CLI 使用。手写见证还包括嵌套的返回路径、同一位置两个候选均匹配、全部失配时字符原样保留、闭括号移动、删除和前方生长导致的范围移动。

慢速参照建立可嵌套的 Axis 对象。在当前轴的前后槽位找邻居，向左走到轴首时递归含义由一条父链循环实现。两套实现使用同一批旧串、忽略集合、输入规则和步数。对长度 0..7、字母表 A/B/+/[/]、最大深度 2 的**所有平衡词**查验邻居及双侧改写，含空串、空枝和前置侧枝。计数包含可改写的忽略符中心。复核另外通过公共命令行检查损坏的回放、括号错误、越界偏移、重复 JSON 键与步数和增长上限。

[实跑汇总](../evidence/v1-checks.txt) · [每词输入与两实现输出](../evidence/short-words.csv.gz) · [已发表输入的实跑结果](../evidence/published-siblings.json) · [同代读旧值](../evidence/crossing.txt)

可用 `python3 -B verify.py --export-corpus /tmp/short-words.csv.gz` 重新生成 CSV。默认复核会将每一行与归档解压内容进行字节对比。受测只含一种固定合成规则集与补充见证。没有执行 LPFG、CPFG 或 L-Py 解释器，也未比较耗时、交互理解速度或外部系统的完整语义。
