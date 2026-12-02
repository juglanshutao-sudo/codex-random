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

打开 JSON 的 `trace`，第一步的 `pair` 会随策略改变。在 `net.wires` 找到 `@a` 或 `@b`，从相连节点的 0 口进入，沿每个 S 的 1 口前进，到 Z 为止。S 的个数就是结果。测试里的独立解码器和补丁回放器都只读通用 JSON，未导入运行引擎。[示例输入](demo/two-sums.json) · [左策略全过程](evidence/v1-left.json) · [右策略全过程](evidence/v1-right.json) · [一步中断](evidence/v1-limited.json)

## 自己编写一个系统

`agents` 将种类映射到辅端口数 0–64。每节点有一个 0 号主端口，随后是 1 至元数的辅端口。`net.nodes` 将唯一节点名映射到种类。`net.interface` 声明有序开放端名，用 `@名字` 作为网线端点。普通端点写成 `节点:号码`。网线无方向，所有节点端口和声明的开放端都应各用一次。用开放端表示未封闭的接口。允许开放端直接连开放端，以及同节点上不同端口相连。纯线圈数由可选的 `net.loops` 保存。标识符以 ASCII 字母开头，之后可用字母、数字、下划线和短横线，最多 96 字符。

规则的 `pair` 写左右种类，`nodes` 声明替换网的新节点，`wires` 列出替换网每一条连线。用 `L:1`、`R:1` 等引用被消耗节点的辅端口。名称 L 和 R 在替换网内保留。主端口已用于匹配。每个接口和新节点端口必须用一次。经典的互异种类约束排除同种规则，互换次序的两个规则也会被判定为歧义。例如加法遇到零时直接接通结果端和剩余加数。

```json
{"pair":["Add","Z"],"nodes":{},"wires":[["L:1","L:2"]]}
```

规则遇到真实节点时按种类确定左右。调度器将可归约的两个节点名排序，再按这对名字的字典序选择首对或末对。没有规则的主口对列在 `unmatched`。其他规则仍可执行；最终还有未匹配对时状态为 `stuck`。所有主口对消失时得到 `normal`。保存当前输出的 `net` 替换输入同名字段即可继续归约。新一次运行的步号从 1 开始。

## 边界与证据

输入以 UTF-8 JSON 保存，限 2 MB。默认 256 步及 4096 节点，可用 `--steps` 与 `--nodes` 调整至 10000 与 20000。预算中断的 JSON 会包含完整的当前网、可选对和已完成的步骤。非法文档在标准错误中产生 JSON 错误，退出码 2。每步会扫描当前连线并保留编辑记录，适合小网教学；大型或需要并行吞吐的计算另有专用运行时。

[立项、参照和阶段记录](evidence/worklog.md) · [V0 组合探针](evidence/v0.py) · [V1 核验输出](evidence/v1-tests.txt)
