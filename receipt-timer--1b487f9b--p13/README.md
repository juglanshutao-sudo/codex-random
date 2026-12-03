# 回执时钟

一段数据在 750 ms 发出，到 2550 ms 恰好收到回执。是先重传，还是先撤销闹钟？本工具给协议课学生和模拟器开发者一份能逐行验算的发送端账本。输入本地事件，查看哪个段最早尚未获确认、为什么采样、哪次期限被替换；也可以指定每一份数据和回执在两程路上的命运，观察不同策略如何改变下一次回执。

## 运行与课堂演示

需要 Python 3.9 或更新版本，只用标准库。以下命令在项目目录运行。

```sh
python timer.py examples/ledger.json
python timer.py examples/ferry.json --compare
python timer.py examples/ferry.json --policy ambiguous --format csv
python timer.py examples/ferry.json --policy rfc6298 --format json --output /tmp/receipt-trace.json
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v
```

先遮住 ledger 表的“期限”列。0 ms 原发第一段，600 ms 的首次确认得到 SRTT 600、RTTVAR 300、RTO 1800。第二段在 750 ms 发出，期限为 2550；800 ms 的发送与 900 ms 的重复确认都保留该期限。2550 ms 先处理确认，第二段随即退出队列。查表写下第 4 段重发时刻、被拒的末次采样及最终估计。答案为 10994 ms、12800 ms 的确认触及重传、SRTT 4675/4 ms。可对照 [演示逐行输出](evidence/ledger.txt) 和 [CSV](evidence/ledger.csv)。

## 两种输入

`end_ms` 是闭区间观察终点，可到 3600000。可选 `granularity_ms` 默认为 1，取值 1–1000。每个事件为 `[时刻,"send" 或 "ack",段号]`。最多 4096 行、512 段。段号为教学用等长段的连续编号，从 1 起；ACK n 表示包含 n 在内的所有数据已收到，ACK 0 表示还没有完整前缀。原发段按实际发送次序连续。允许乱序排列输入时刻，同优先级按输入次序执行。ACK 不能超前确认。同刻依次处理数据抵达、ACK 抵达、有效超时、计划原发。仅在队列先前为空时，新发送才启动时钟。每次新确认后，有在途段就以当前 RTO 重启，否则停钟。闹钟带世代号，过时条目从事件堆中取出即丢弃。

- **给定回执。** [ledger](examples/ledger.json) 固定发送端可见事件，可用于解释抓包中假设的到达时间。不同策略共享该输入时，不能从共同的 ACK 时间推论哪个重传改变了接收端状态。
- **生成回执。** [ferry](examples/ferry.json) 仅写原发事件及 `routes`。每段映射到按尝试次数索引的列表，用尽后重复最后一项。`null` 为数据丢失，`[去程,回程]` 为两次单向延迟，`[去程,null]` 为接收成功、回执丢失。延迟为正整数。接收端缓存乱序数据，每次收到一份均产生当前连续前缀的 ACK。两种模式互斥。

## 数值与轨迹

首次往返样本 R 令 S=R、V=R/2。后续先更新 V=(3V+|S−R|)/4，再更新 S=(7S+R)/8。JSON 和 CSV 将 S 与 V 导出为精确分数字符串。定时单位毫秒，RTO=ceil(S+max(G,4V)) 并限制在 [1000,60000]。初值 1000。有效超时重发最旧段，RTO 加倍且最高 60000，再启钟。重复与陈旧 ACK 均不重启。累计 ACK 新覆盖的段若含任何重传，保守拒绝该组样本，保留退避；否则采最大新段的一个样本。下一次无歧义样本可重算 RTO。握手已经结束，省略时间戳、快重传、拥塞控制、字节序列环绕与真实套接字。

轨迹每行为事件处理后的状态。`acked` 为发送端已确认前缀，`oldest..high` 为当前在途闭区间，`oldest=null` 为空。`attempt` 为原发或超时发送的尝试序号。`deadline_ms` 为绝对期限，`generation` 为逻辑闹钟代数。`reason` 依次可见原发 new-data、有效样本 sample、重传歧义 karn-ambiguous、重复 duplicate、陈旧 stale-ack、最旧重发 oldest-unacked 及接收端新到/重复 receiver-new/receiver-duplicate。错误基线标出 unsafe-last-transmission。观察终点可以仍有在途段，汇总中的 pending 和最后期限保留这一事实。

## 同一路线的对照

固定策略始终使用 1000 ms，即使超时也维持固定间隔。错误采样策略与标准策略共享公式及退避，但对歧义 ACK 取被覆盖的最大重传段从最近一次发送至 ACK 的差值。各策略生成自己的 ACK，三次运行均在 19000 ms 截止，均确认全部六段。

| 策略 | 超时重发次数 | 接收端已持有该段时发出的重传 | 有未确认段的总时长 ms | 最后推进 ACK ms |
|---|---:|---:|---:|---:|
| RFC 6298 | 2 | 1 | 8770 | 12300 |
| 固定 1000 ms | 3 | 2 | 4470 | 11400 |
| 错采歧义 | 3 | 2 | 6732 | 11985 |

接收方已持有的副本仍可能带回此前丢失的 ACK。表中“已持有”只度量这一可验证事实。总时长为观察窗内在途数量大于零的时间积分；多段重叠只计一次。此次路线的固定策略更快收齐，也重复发送了更多已到达的数据。所有结果都依赖所给路径。[完整机器汇总](evidence/compare.json) · [标准策略完整轨迹](evidence/ferry.json)

## 资料、检验与不确定性

最难复核的是估计器的更新次序、同一时刻的调度以及一个累计确认混合覆盖多次传输。仅从抓包一般不能复原发送端实际选样；此处公开一条保守的可复现规则。批内调研者已核看下列三个公开来源。

- RFC 6298 第 2、3、5 节给出偏差更新顺序、Karn 采样及计时器生命周期。本作为已有连接实现这些规则的离散模型，未覆盖握手时的初始超时回退。 [RFC 6298](https://www.rfc-editor.org/rfc/rfc6298.html)
- ns-3 的估计器是综合网络模型的一部分，可接入更多协议和仿真环境。本作以小型固定路径契约和每一行有理数供手工复核。 [ns-3 RTT estimator](https://github.com/nsnam/ns-3-dev-git/blob/master/src/internet/model/rtt-estimator.cc)
- Wireshark 能从真实包迹标注重传、乱序等；本作读取本地 JSON，输出明确的发送端状态及选样依据，不读取 pcap。 [Wireshark TCP Analysis](https://www.wireshark.org/docs/wsug_html_chunked/ChAdvTCPAnalysis.html)

[阶段笔记](evidence/stages.md) 记载预设验收条件与验证命令。源码、用例和两条路线均为本批原创。

## 对照同一副本的去程与回程

`python timer.py examples/ferry.json --contrast rfc6298 fixed` 并排报告首个计时或事件差异、共有重发前缀及首个不同的重发尝试。每个到达和由它生成的 ACK 保留原发段号和尝试次数。这样可以区分“ACK 的累积编号”和“触发这条 ACK 的副本”。一个策略此后没有重发会给出空见证，显式回执脚本的来源未知，`route_provenance` 为 false。[逐事件对照](evidence/contrast.json) · [数值与因果回归](evidence/test-v3.txt)
