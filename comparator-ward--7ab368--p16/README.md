# 比较器修理间

给算法学习者和课堂助教的离线修线题。你负责一条偶尔错排的流水线。先找出能让旧线路出错的输入，按工单更换有限的连接，再拿一张可以独立重算的通行证。题单可印在 A4 纸上。[双轨分诊题单](examples/repair-ticket.svg)

## 第一张工单

需要 Python 3.10 或更高版本。在线号从 0 开始的图上自左向右穿过每层。每个比较器把较小数送往小线号。终端进入本目录后运行：

```sh
python ward.py inspect examples/01-middle.json
python ward.py trace examples/01-middle.json 0101
python ward.py submit examples/01-middle.json 0101 M=2 --save my-ticket.json
python ward.py verify examples/01-middle.json my-ticket.json
```

最初 0101 经过两层仍是 0101。修好后得到 0011。一次提交需同时提供有效的旧网络反例与合格的维修。第二题可尝试数值输入 `python ward.py trace examples/02-twin.json 50,-8,50,1,2`。数字重复、负数、科学记数法均可使用，输出包括每层的数值和可重放的二值反例（若有）。

| 工单 | 玩法 |
|---|---|
| [未归位的中距](examples/01-middle.json) | 找出一个失序对，选对补线位置 |
| [双轨分诊](examples/02-twin.json) | 两处同层维修，寻找避免端点冲突的接线 |
| [两扇候诊门](examples/03-alternate.json) | 同一故障的等价修法分别发生在哪一层？ |
| [缺一张工单](examples/04-short.json) | 检验预算是否足够，允许结论为无解 |

`python ward.py solve examples/02-twin.json` 揭晓槽位限定内所有最少编辑方案，包括全枚举数、冲突数、预算外候选数。每个槽位选择索引 0 代表保持原状，改不同槽各消耗一个额度；非空原状选项可用于替换已有门。层、线路及选项全部从 0 编号。要印其他工单可运行 `python sheet.py examples/03-alternate.json > sheet.svg` 并用浏览器打印。阈值取任一相邻失序输出中的较小值，以严格大于此数生成 1。比较交换与该映射可交换，因此二值输入全过足以判定有限接线可排序任意有限全序值。

## 范围与再现

支持 2–10 根线、1–32 层、最多 8 个可改槽，最多 8192 个候选。每层一条线只能接一个门。有限范围的最少编辑仅对给定题面成立。证书绑定题面内容，复验时重新计算全部二值输入与逐层轨迹。打印题单用于小规模课堂工单；大图的阅读需自行缩放。命令只依赖 Python 标准库，所有数据在本地处理。

```sh
python feasibility.py
python -m unittest -v
python exam.py
```

[阶段记录](ITERATIONS.md) · [全排列对照](evidence/v1-crosscheck.json) · [示例通行证](evidence/tutorial-certificate.json)

## 参照、需求、授权

CS Unplugged 的课堂活动让学生沿比较节点走过，扩展活动鼓励设计和测试网络，本作给每个玩家可验收的反例及修复工单。[课堂活动](https://classic.csunplugged.org/activities/sorting-networks/)

Parberry 的 Verify and Draw 展示按层验证和绘图，本工具增加强制故障见证、候选预算、重复数值轨迹与存档重核。[工具说明](https://ianparberry.com/sortingnetworkviewer/html/index.html)

Dobbelaere 的目录区分网络门数与层数，本作另计编辑槽的数量，公开受约束的不同最优解。[网络目录](https://bertdobbelaere.github.io/sorting_networks.html)

四线五门教程采用通用比较网络，另外三道维修题与工单排版为本项目编写。源代码、图纸和题库按 MIT 许可，外部材料仅引用。

保存新通行证需指定尚不存在的文件名。文件系统须支持同目录硬链接；已有文件、别名、路径无效或落盘失败会返回错误，原有数据保留。

### 怎样解释预算不足

`python ward.py diagnose examples/04-short.json` 逐一尝试允许插槽的所有组合，并按修改槽数列出合法接线与完全修复数。额度内最接近者先按失败输入数、再按改动数排序，平局取题面选项顺序第一组。「缺一张工单」中改 B 能使 32 个输入的 31 个正确；仅存的 10000 会被排成 00010。改两槽才能通过。若题目给出的全部选项也无法排序，所需预算为 JSON 的 null，附有额度内错误最少的实例及完整反例轨迹。[预算诊断](evidence/v3-budget-gap.json) · [3–7 路全排列交叉对照](evidence/v3-widths.json)

## 本次交付的复验依据

五线工单在一槽预算内最多排对 31/32 个二值输入，再多一槽可全部通过；旧题面同路径保存会被拒绝。 受验版本 `1afd32185189`。[source 复验](../_lab/batches/20261202-7ab3684e07cb/reviews/P16/source/V3.md) · [批次复现入口](../_lab/batches/20261202-7ab3684e07cb/README.md)
