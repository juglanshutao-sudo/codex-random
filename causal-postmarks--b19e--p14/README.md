# Causal Postmarks · 因果邮戳

编辑部的一份稿件经过编辑、印刷、校对三个进程。打印机备好印版时，编辑一定已经发稿了吗？将各端 JSONL 日志交给命令行，可以看到每一步获取的因果信息、两个事件之间最短的证据链，以及谁能与指定事件并发。适合重放分布式系统课程的小型异步轨迹。

## 跑通一个故事

需要 Python 3.10+ 标准库。在本目录执行下列命令。可把三个完整文件打乱、合成一个文件或分片交付。

```sh
set -- examples/desk.jsonl examples/editor.jsonl examples/press.jsonl
python3 postmarks.py compare approve pitch "$@"
python3 postmarks.py compare edit read "$@"
python3 postmarks.py concurrent edit "$@"
python3 postmarks.py clocks "$@" > /tmp/postmarks-clocks.json
python3 postmarks.py audit "$@"
```

- 校对员的 `approve` 晚于编辑的 `pitch`。沿 `pitch → read → ink → proof → approve` 可逐边追查本地步骤与传递的消息号。反向提问时，证据仍按原因到结果排列。[因果证明](evidence/compare-approve-pitch.json)
- `edit` 和 `read` 的向量依次为 `[0,2,0]` 和 `[0,1,2]`，列顺序是 desk、editor、press。前者多看见一个编辑步骤，后者先看见印刷事件，两者都没有完整包含对方的过去。[并发证书](evidence/compare-edit-read.json)
- `concurrent edit` 返回六个与 edit 分别不可比的事件。这个邻域中的事件仍可彼此先后。`clocks` 输出各节点及全部带标签的直接边。`audit` 从日志序号和消息对端另行遍历每对事件。九个事件的 81 个有序对均通过。[并发邻域](evidence/concurrent-edit.json) · [完整向量与边](evidence/clocks.json) · [可达性核验](evidence/audit.json)

## 输入与诊断

每个非空行是 UTF-8 JSON 对象。使用 `id` 标识全局唯一事件，`process` 标识同一顺序执行通道，`seq` 为从 1 起连续的正整数。每个 `kind` 取 `local`、`send` 或 `receive`。发送和接收各含一个相同的 `message` 标识。所有标识必须为非空白可打印字符串。事件或消息身份应跨日志区分不同运行、重启和重试。

```json
{"id":"ink","process":"press","seq":3,"kind":"send","message":"proof#71"}
```

本模型要求封闭记录，每次点对点投递恰有一发一收。已发未收的消息也会报错。重传、广播、不同线程及进程重启需在采集时分配独立的投递或通道身份。全序仅由本地序号规定。物理时刻、多播、共享内存或未记录的同步关系均未建模，因此并发指相对于提交证据没有先发生路径。输入顺序无需与发生顺序一致，消息亦可乱序到达。

```sh
python3 postmarks.py audit examples/cycle.jsonl
python3 postmarks.py clocks examples/open.jsonl
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

前两项分别返回退出码 1 和 JSON 错误。循环报告包含实际闭合有向边，未配对报告给出消息号与已有端点。非法模式、重复事件、重复端点、本地序号断裂及未知查询 ID 同样拒绝。输入文件缺失或参数错误返回 2。正常结果在 stdout，诊断在 stderr。JSON 字段严格校验，格式错误附原文件行号。[循环样本诊断](evidence/cycle.json) · [缺失端点诊断](evidence/open.json) · [测试原始结果](evidence/tests-v1.txt)

## 实现与规模

建图时加入相邻本地事件边和消息投递边。拓扑就绪时所有前驱向量已逐分量取最大值，随后仅将当前进程的分量增加一。每个分量记录已见的该进程序号上界。从这一定义及进程内连续次序，可归纳得到每个向量精确编码该事件的因果过去（含自身）。不同事件的向量逐分量非严格递增即严格先发生。相同事件单列为 same。

设 N 个事件、P 个进程、E 条直接边。排序及就绪堆最多用 O(N log N)，传播为 O(P(N+E))，空间 O(NP+E)。有序查询通过广度优先搜索返回一条最少直接边的证明。并发查询以 O(P) 的分量比较取得两处相反不等式。audit 逐源遍历，约 O(N(N+E+NP)) 时间，面向课堂规模的完整对拍。源码及示例均为本项目原创。[参照与迭代](NOTES.md)

## 检查分布式快照

`python postmarks.py cut --through pitch --through coffee --through plates examples/desk.jsonl examples/editor.jsonl examples/press.jsonl` 同时截取各进程至指定事件，省略的进程取空前缀。每进程只能给出一个截止点。消息已经发送且尚未接收时进入 `sent_not_received`；已接收却未发送时，`consistent` 为 false 并给出消息两端。模型的全部因果边由进程内次序和消息构成，逐进程前缀已满足前者，因此检查跨切口的消息边即可判定因果闭合。该命令离线检查现有日志中的候选切口。[一致切口](evidence/snapshot.json) · [不一致见证](evidence/inconsistent-cut.json)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
