# 双端口算术台 · Port Redex

把两组一元加法放进同一张交互网。选择先从哪个主端口开始，观察两条不同的轨迹如何各自留下 5 与 2。也可以自己定义任意元数的符号与局部规则。每一步输出实际删除、新建的节点与已接好的线，便于逐步回放。

## 运行

需要 Python 3.9 或更高版本。源码仅使用标准库。在本目录执行以下命令。

```sh
python3 port_redex.py demo/two-sums.json --strategy left > /tmp/port-redex-left.json
python3 port_redex.py demo/two-sums.json --strategy right > /tmp/port-redex-right.json
python3 port_redex.py demo/two-sums.json --steps 1
python3 -B -m unittest -v
```

生成的结果自带原始规则、初态与预算，可保存后回放。下面三个命令分别检查整条轨迹、查看第一步后的结果端以及读取最终加数。

```sh
python3 port_redex.py replay /tmp/port-redex-left.json --input demo/two-sums.json
python3 port_redex.py inspect /tmp/port-redex-left.json --at 1 --port @a --text
python3 port_redex.py inspect /tmp/port-redex-left.json --at 5 --text
```

第一步后 @a 连着一个 S，后面仍是等待归约的 Add。第五步后 @a 经五个 S 到 Z，@b 经两个 S 到 Z。把第一份命令输出的策略换为 right，可以观察另一组加法先取得进展。每个 JSON 快照都保留完整中间图、可选主口对、未匹配对和核验的总步数。[第一步现场](demo/partial-sum.txt) · [最终读数](demo/final-sums.txt) · [可回放的算术凭据](demo/left.receipt.json)

### 跟踪一根会闭合的线

```sh
python3 port_redex.py inspect demo/circle.receipt.json --at 0 --port @u --text
python3 port_redex.py inspect demo/circle.receipt.json --at 1 --port @u --text
```

在零步现场，@u 经旧线到 one:2，经规则到 two:1，再经旧线到 @v。一条独立的旧线与规则线首尾相接，构成第四个线圈。一步后，@u 与 @v 直接相连，@keep 与 @still 仍彼此连接。输出中的 context 表示原网线段，rule 表示替换网线段。绑定表将规则的 L、R 和局部名字对应到实际节点。省略 --text 会返回 JSON，其中 paths 按行进方向记录各段的来源与两个端点。[圈示例原始输入](demo/wire-circle.json) · [归约之前](demo/circle-before.txt) · [归约以后](demo/circle-after.txt)

### 核验外部记录

replay 会从源图开始按指定策略选择活动对、实例化规则，再比对各步的节点、连线与新增圈数，通过后施用保存的编辑。它还核对终图、剩余对与停止原因。改动了后续编辑时，查看较早帧同样会报出不一致的步号。--input 将记录绑定到指定的原始程序，校对对象字段时忽略键顺序。单独回放检查的是内部一致性。旧版记录没有自带输入和预算，例如可执行以下命令。

```sh
python3 port_redex.py replay evidence/v1-limited.json --input demo/two-sums.json --steps 1
```

## 自己编写一个系统

`agents` 将种类映射到辅端口数 0–64。每节点有一个 0 号主端口，随后是 1 至元数的辅端口。`net.nodes` 将唯一节点名映射到种类。`net.interface` 声明有序开放端名，用 `@名字` 作为网线端点。普通端点写成 `节点:号码`。网线无方向，所有节点端口和声明的开放端都应各用一次。用开放端表示未封闭的接口。允许开放端直接连开放端，以及同节点上不同端口相连。纯线圈数由可选的 `net.loops` 保存。标识符以 ASCII 字母开头，之后可用字母、数字、下划线和短横线，最多 96 字符。

规则的 `pair` 写左右种类，`nodes` 声明替换网的新节点，`wires` 列出替换网每一条连线。用 `L:1`、`R:1` 等引用被消耗节点的辅端口。名称 L 和 R 在替换网内保留。主端口已用于匹配。每个接口和新节点端口必须用一次。经典的互异种类约束排除同种规则，互换次序的两个规则也会被判定为歧义。例如加法遇到零时直接接通结果端和剩余加数。

```json
{"pair":["Add","Z"],"nodes":{},"wires":[["L:1","L:2"]]}
```

规则遇到真实节点时按种类确定左右。调度器将可归约的两个节点名排序，再按这对名字的字典序选择首对或末对。没有规则的主口对列在 `unmatched`。其他规则仍可执行；最终还有未匹配对时状态为 `stuck`。所有主口对消失时得到 `normal`。保存当前输出的 `net` 替换输入同名字段即可继续归约。新一次运行的步号从 1 开始。

## 边界与证据

输入以无 BOM 的 UTF-8 JSON 保存，限 2,000,000 字节。回放文件限 64,000,000 字节。默认 256 步及 4096 节点，可用 `--steps` 与 `--nodes` 调整至 10000 与 20000。预算中断的 JSON 会包含完整的当前网、可选对和已完成的步骤。非法文档在标准错误中产生 JSON 错误，退出码 2。所有已执行差分的紧凑 JSON 总量限定为 4,000,000 字节，超过后在整步边界返回 trace-limit。inspect 的数字读数使用 Z（0 个辅口）与 S（1 个辅口）这一约定；其他节点报告停在何处，普通端口探针也可用于自定义符号。每步会扫描当前连线并保留编辑记录，适合小网教学；大型或需要并行吞吐的计算另有专用运行时。

[立项、参照和阶段记录](evidence/worklog.md) · [V0 组合探针](evidence/v0.py) · [V2 回放核验](evidence/v2-tests.txt) · [V3 检视与完整回归](evidence/v3-tests.txt) · [真实轨迹上限实验](evidence/v3-budget.txt)

[独立终验与受审提交](reviews/accepted.md)
