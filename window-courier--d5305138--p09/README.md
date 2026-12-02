# Window Courier · 有序信使

**把真实字节文件送过丢包、乱序、复制和损坏链路，再逐字节核验并精确重放的 Selective Repeat 协议实验器。**

默认报文明确携带有限 `epoch + seq`，epoch 不重用；实验性的 `seq-only` 模式保留旧 DATA 和旧 ACK 跨回绕造成错误的真实反例。发送端宣布完成不等于文件正确：独立 oracle 会读取原件、恢复文件和交付事件进行完整字节比较。

**状态：V3 1.1.0，已实现故障见证缩减器并完成作者实测，等待新固定版本的独立终审。** V1 的历史独立初审为 pass，但原始评审日志在环境替换中丢失，当前证据状态仍为 unable_to_verify；不能沿用成 V3 通过。原 1.0.0、恢复版 1.0.1 和本版的新执行证据分开保存。详见 [历史与恢复清单](docs/delivery-manifest.md) 和 [审查状态](docs/reviews/README.md)。

![实际故障见证缩减结果：相同错误字节、5项已选干预缩到1项；不是浏览器截图](evidence/v3/workflow/reduction-preview.png)

V3 固定输入、完整协议配置和精确错误结果，通过实际运行状态机缩减网络干预。完整 wire 字节及其出现次数决定干预匹配，删除早期故障后不会把后来不同字节的包误当成同一 tx。完成时只报告指定单项删除邻域的 **1-minimal**；预算不足、未排空的运行和未验证邻居都保留为 **unknown**。

## 快速体验

需要 Python 3.10+，运行和测试只依赖标准库。命令在本项目目录执行；每个输出目录必须尚不存在。

```bash
python3 -m window_courier simulate examples/payload.bin \
  --output out/first-run --faults examples/mixed-faults.json \
  --seq-bits 2 --window 2 --chunk-size 16 --seed 7
python3 -m window_courier verify out/first-run --source examples/payload.bin
python3 -m window_courier replay out/first-run --output out/replayed
python3 -m window_courier inspect out/first-run --event timeout --limit 10
python3 -m window_courier render out/first-run --output out/timeline.svg --limit 12
```

1.1.0 重新执行的同配置示例精确恢复 **513 字节**，经过 **8 次序号回绕、3 次重传、2 次丢包、3 个额外副本、1 次 CRC 损坏和 1 次副本过期**；发送端第 **189 tick** 完成。见 [真实命令记录](evidence/v3/legacy/transcript.txt)、[原始事件](evidence/v3/legacy/mixed/events.jsonl)、[独立核验](evidence/v3/legacy/mixed/verification.json)。

也可安装：

```bash
python3 -m pip install .
window-courier --help
window-courier simulate /path/to/your-file.bin --output out/my-run --seed 713
```

构建需要 setuptools，运行无额外包。已实际构建安装 1.1.0，在隔离工作目录中确认 `__file__` 指向安装目标，完成 311 字节带故障传输，以及安装版的编辑、重播、缩减和核验；共 11 个实际子进程。见 [安装记录](evidence/v3/package-install.txt)、[入口与工作流检查](evidence/v3/package-smoke.txt)。

## 把失败缩成可复查的见证

下面的例子有六项网络干预，使用刻意不安全的 seq-only 模式产生字节替换。`simulate` 的预期退出码为 3；导出与缩减是以重现这个明确错误为目标的命令。

```bash
python3 -m window_courier simulate examples/alias.bin --output out/noisy-failure \
  --identity seq-only --seq-bits 2 --window 2 --chunk-size 1 \
  --delay-max 1 --timeout 50 --faults examples/reducer-data-noisy.json
# 预期 exit 3，保存实际错误字节。
python3 -m window_courier witness-export out/noisy-failure --output out/witness.json
python3 -m window_courier witness-edit out/witness.json \
  --disable d000002 --output out/edited.json
python3 -m window_courier witness-run out/edited.json --output out/edited-run
# 预期 exit 0：精确重现绑定的故障。此处的0不表示文件传输正确。
python3 -m window_courier replay out/edited-run --output out/edited-replay
# 预期 exit 3：字节仍错，但严格重播相同。
python3 -m window_courier reduce out/edited.json --output out/reduced --max-runs 100
python3 -m window_courier verify-reduction out/reduced --witness out/edited.json
python3 -m window_courier inspect out/reduced/best --event deliver --limit 12
python3 -m window_courier render out/reduced/best --output out/reduced.svg
```

每条命令可在新进程中独立执行；JSON 带原件、配置、原始完整决策和错误谓词，不依赖内存会话。上面实际的编辑后流程从 5 项缩至 1 项，仍在偏移 4 把 `04` 错交成 `00`；删除最后一项则恢复正确。原始六项案例可同样缩到一项。保存的原始/最优 bundle、每个实际候选的完整决策与事件指纹、最终邻居覆盖和证书可重新执行核验。

| 实际小规模穷举 | 候选子集 | 独立模型与真实 CLI | 缩减后干预 | 结果 |
|---|---:|---|---:|---|
| 旧 DATA 字节替换，6 项 | 64 | 全部 wire 决策及输出逐字节相同 | 1 | 1-minimal |
| 旧 ACK 长度不足，6 项 | 64 | 全部 wire 决策及输出逐字节相同 | 2 | 1-minimal |
| 旧 ACK，max-time=50，2 项 | 4 | 包含 1 个实际 unknown 邻居 | 2 | unknown，拒绝最小性主张 |

这里的独立小模型不导入任何产品模块，使用单独的 wire/CRC 编解码与排序事件表；它穷举全部小案例子集，直接比较源 bytes、交付流和真实 CLI 输出。它是作者的独立 oracle 测试，不是独立评审批准。见 [132 个原始子集结果](evidence/v3/exhaustive-final/subset-results.jsonl)、[147 个 CLI 实际进程记录](evidence/v3/exhaustive-final/commands.jsonl)、[34 命令完整工作流](evidence/v3/workflow/transcript.txt)。

**干预粒度和判定边界：** 每项是某次原始 wire 出现的整份副本表；删除后改成 `delay_min` 后到达的一份完整副本。输入、Config、延迟数值和单个副本内容不参与搜索。错误类别还绑定恢复文件长度、完整哈希、首个差异位置及字节，因此另一个字节替换或另一种失败都不能顶替原错误。完整说明与证书格式见 [缩减器手册](docs/reducer-guide.md)。

`--max-runs` 包含原始严格重播和初始候选；0 次也合法并保存 unknown。`verify-reduction` 使用自己的运行预算；历史保存的结论不会替代新执行。单个模拟的时间/事件预算仍严格固定，哪怕部分字节已经正确，未完整排空也不能作为确定的通过邻居。

## 能够反驳错误保证的两个反例

窗口不超过序号空间一半，不能独自解决“旧报文活到下一轮”的歧义。DATA 反例使用 M=4、W=2，让初始 seq0 的副本留到 tick5，同时把新一轮真正的 seq0 延迟到 tick19；旧副本没有超过 L=100。

```bash
python3 -m window_courier simulate examples/alias.bin \
  --output out/unsafe --identity seq-only \
  --seq-bits 2 --window 2 --chunk-size 1 --delay-max 1 --timeout 50 \
  --faults examples/wrap-alias.json
# 预期 exit 3：第4字节应为04，却被旧00替代。

python3 -m window_courier replay out/unsafe --output out/unsafe-replay
# 预期 exit 3：重放精确再现错误，不把重放成功等同于传输正确。

python3 -m window_courier simulate examples/alias.bin \
  --output out/protected --identity epoch \
  --seq-bits 2 --window 2 --chunk-size 1 --delay-max 1 --timeout 50 \
  --faults examples/wrap-alias.json
# 预期 exit 0：旧epoch被拒绝，12字节完整恢复。
```

第二个反例 `examples/ack-alias.json` 把旧 ACK 留到序号重用后，再丢掉真正的新 DATA。运行方法如下；去掉 `--identity seq-only` 得到 epoch 对照。

```bash
python3 -m window_courier simulate examples/alias.bin \
  --output out/old-ack --identity seq-only \
  --seq-bits 2 --window 2 --chunk-size 1 --delay-max 1 \
  --timeout 30 --max-time 500 --faults examples/ack-alias.json
```

当前实际结果：DATA 基线交付12字节但第4字节错误；ACK 基线交付 `0001020308050a0b` 共8字节，也在第4字节偏离。两者的发送端均宣布完成，但 oracle 均拒绝。对应 epoch 模式分别在28和44 tick精确恢复12字节。1.1.0 的成功、失败和失败重播束都保存在 [新演示目录](evidence/v3/legacy/)，1.0.1 原件仍留在 `evidence/recovery/`。

## 真正运行的状态机

发送端有滑动窗口和每帧计时器；乱序 ACK 单独确认相应帧，其他帧超时不会让已确认帧重新发送。窗口左端只越过连续确认前缀，计时器代次使陈旧超时失效。接收端缓存当前窗口内乱序数据，对近期已交付帧重复 ACK，只交付连续 DATA。

FIN 是占用一个身份的独立报文，接收端必须等前面全部数据连续交付后才关闭。关闭后仍重新确认近期帧，因此最终 ACK 丢失也可以恢复。接收端的构造函数和 `receive(raw)` 接口都没有原件、期望总长度、原件哈希或发送端绝对帧索引。

### 明确在线上的有限身份

| 字段 | 实际字节数 | 含义 |
|---|---:|---|
| magic / version / kind | 2 / 1 / 1 | 格式以及 DATA、FIN、ACK |
| epoch | 4 | uint32，配置约束有效位数1–32 |
| seq | 2 | uint16，配置约束有效位数1–16 |
| payload length | 2 | 当前负载长度 |
| payload | 0–65535 | 实际源字节；FIN/ACK为空 |
| CRC32 | 4 | 模拟位翻转检查 |

大端编码，固定开销16字节。没有线上的绝对编号、tx ID或attempt。发送端本地索引可以出现在观察日志里；故障规则的 `tx` 是链路第几次发送，二者都不进入接收端输入。

设 M=`2**seq_bits`，限制 `1<=W<=M/2`。seq每M帧回绕，默认epoch随之递增，但epoch自身永不重用。总DATA帧加FIN超过 `M * 2**epoch_bits` 时，**发送前拒绝整个实验**。这公开扩大了身份空间，没有宣称仅凭b位序号能无限运行且抵抗无限陈旧副本。完整边界与论证见 [协议说明](docs/protocol-notes.md)。

### 生命周期、顺序与终止

- 每个运行是全新隔离会话：起始链路为空、双方配置一致、从(0,0)开始。不建模握手、重启、跨会话旧包注入。
- 每个副本从发送时计算寿命。`delay<=L`到达，`delay>L`在L时过期；ACK是有新出生时间的新报文。默认L=100。
- epoch不重用时，安全性不依赖“寿命短到刚好赶在回绕前消失”。成功终止仍要求必要的DATA和ACK最终能够送达，持续全丢包会明确失败。
- `--max-time`、`--max-events`达到预算就保存部分结果并返回exit3。它们限制模拟时间与处理事件数，不是内存的硬上限或无条件收敛证明。
- 发送端完成后继续排空滞留副本。同tick先到达、再过期、再计时器，其余按入队顺序；ACK恰好在RTO到达不会导致额外重传。

## 自定义故障脚本

```json
{
  "schema": "window-courier-faults-v1",
  "rules": [
    {"label": "首次DATA0丢失", "match": {"kind": "DATA", "epoch": 0, "seq": 0, "nth": 1}, "copies": []},
    {"label": "乱序复制且一个副本损坏", "match": {"kind": "DATA", "epoch": 0, "seq": 1, "nth": 1},
     "copies": [{"delay": 9}, {"delay": 2, "flip_byte": -1}]}
  ]
}
```

匹配条件可用 `kind/epoch/seq/nth/tx`，省略即通配。`nth`表示相同 `(kind,epoch,seq)` 在链路上出现的次数，包含重传；seq-only模式也包含后续回绕。第一条匹配规则完整替代随机行为。空副本表表示丢包，多副本表示复制，每条最多16个；`flip_byte`翻转指定字节最低位，负数从尾部计数，CRC不重算。

未匹配时使用seed和随机参数，例如：

```bash
python3 -m window_courier simulate examples/payload.bin --output out/seeded \
  --seed 713 --data-loss 0.2 --ack-loss 0.2 --duplicate 0.25 \
  --corrupt 0.05 --delay-max 9 --timeout 25 --json
```

## 保存与独立核验

| 文件 | 内容 |
|---|---|
| input.bin | 实际原件副本；`verify --source`可对照独立原件 |
| recovered.bin | 接收端实际交付内容，失败时也保留部分或错误字节 |
| events.jsonl | 发送、到达、丢弃、超时、缓存、逐帧交付与关闭事件 |
| decisions.json | 每次发送的完整wire hex、发送tick、网络副本决策 |
| manifest.json | 配置、统计、四个核心文件SHA-256 |
| verification.json | 当次oracle结果；verify会重算，绝不信任已有结论 |

重放重新执行状态机，不是复制恢复文件。每次发送都核对记录的发送时间、类型及全部wire字节，拒绝缺失、多余、篡改与分歧决策，并最终比较输出、事件和统计。重放不回退到RNG。

独立oracle不导入协议或模拟器。它完整比较源/恢复bytes，并从交付事件base64与连续offset独立重建字节流，核对关闭事件。SHA-256用于发现意外变更，不是抵抗所有文件协同伪造的签名。CRC32也不是认证。

传输命令退出码：**0**字节核验成功；**2**输入/参数/文件错误；**3**未完成或 oracle 失败；**4**重播/核心束完整性分歧。新增见证命令的 **0** 表示目标故障重现或声明的 1-minimal 证书核验成功，**3** 表示已知不匹配目标，**5** 表示 unknown/预算不足；伪造证书为 **4**。现有输出不会被覆盖。`--json` 输出机器可读信息，错误写 stderr。

## 当前环境重新实测

```bash
python3 -m unittest discover -s tests -v
python3 scripts/run_matrix.py --output out/matrix
python3 scripts/reproduce_demo.py --output out/reproduction
python3 scripts/audit_reducer.py --output out/exhaustive
python3 scripts/reproduce_reduction.py --output out/reduction-workflow
```

Python3.12.16、Linux x86_64 下，1.1.0 的 **35 项测试通过、288 条件矩阵全部通过**；新增 **132 子集**有独立小模型与真实 CLI 的逐字节对照。这些数字来自本次新执行。旧 21 项测试保留，新增 14 项验证 wire 重定向、明确错误绑定、预算、证书和完整 CLI。

| 冻结配置 | 条件数 | 精确字节通过 | 重传总数 | 完成tick范围 |
|---|---:|---:|---:|---:|
| 无损，delay1–3，RTO25 | 96 | 96 | 0 | 17–391 |
| DATA/ACK各20%丢包、25%复制、5%损坏、delay1–9，RTO25 | 96 | 96 | 3376 | 127–2805 |
| 同概率配置，RTO3 | 96 | 96 | 15875 | 42–988 |

这是正确性压力矩阵，不是公平配对的RTO性能比较：窗口和超时会改变发包次数与随机数消耗。tick是抽象时间，链路不模拟带宽串行化、共享队列和拥塞，bytes/tick不能解释成真实网络吞吐。oracle失败时该指标只是源长度除以协议完成时间，不能算有效交付。

时间字段分别是发送端最后必要ACK的 `completion_tick`、接收端连续FIN的 `receiver_complete_tick`、最后链路活动的 `quiescence_tick`、整个事件队列结束或预算停止的 `last_tick`；失效计时器不会虚增链路静默时间。

证据：[测试原始输出](evidence/v3/unittest.txt)、[原矩阵冻结协议](docs/experiment-protocol.md)、[V3 冻结评估协议](docs/reducer-experiment-protocol.md)、[288 原始行](evidence/v3/matrix/matrix.csv)、[摘要](evidence/v3/matrix/matrix-summary.json)、[阶段记录](docs/iterations.md)。

SVG渲染使用标准库。可选PNG预览需要Matplotlib，当前已实际生成并打开检查；它是日志图，不是浏览器截图：

```bash
python3 scripts/render_preview.py out/reproduction/mixed out/preview.png --limit 12
python3 scripts/render_reduction.py out/reduction-workflow/reduced out/reduction-preview.png
```

## 参照与范围

实际阅读并在恢复阶段再次核对 RFC2018、Kurose/Ross 作者 SR 教学材料、ns-3 官方 TCP 模型/测试文档；另读了 RFC1982。V3 实际阅读 Zeller/Hildebrandt 原作者论文的三态测试、最小性定义及缩减算法章节。读取范围、许可证与需求推断见 [references.md](docs/references.md)。使用已知 SR 与故障缩减方法，没有新传输理论或全局优化主张。

V1使用固定RTO、不可撤回单帧ACK、单会话、CRC32和最多16MiB内存输入。不提供TCP SACK字节区间、拥塞控制、真实带宽、握手、安全认证、跨会话恢复或流式巨型文件。没有真实网络或硬件验证。

V3 限定至 100000 条原始决策和 1024 项干预；运行次数预算不等于内存或墙钟硬配额，候选日志缓存会占内存。哈希是绑定与完整性检查，不能替代签名；可用独立保留的 `--witness` 锚定整个输入见证。相同 wire 的 ACK 在 unsafe 模式跨轮仍可能无法区别逻辑世代；出现次数只是声明的可观察网络语义，未作为隐藏编号送入接收端。

当前等待由根代理固定 V3 源码并交原 reviewer 重新独立终审，未自行填入通过。全部提交与远端保存由根代理核对，不虚构 Git SHA。
