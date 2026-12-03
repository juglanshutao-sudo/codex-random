# 循环节拍 · Cycle Tempo

> V3 已通过独立终验。[评审与版本](../_lab/batches/20261202-f76466f912/reviews/P15/README.md) · [批次运行记录](../_lab/batches/20261202-f76466f912/clean-run/README.md) · [同批作品与启动命令](../_lab/batches/20261202-f76466f912/README.md)

检查一组重复发生的事件，找出限制长期速度的反馈环。输入是一张强连通有向多重图，每条边规定下轮相对上轮的整数延时。输出精确的每步周期、一条达到该周期的临界环，以及独立验算周期上界的节点势。

## 从一台检测工位开始

Python 3.8 或更高版本，仅用标准库。在本目录运行：

```bash
python3 tempo.py solve examples/inspection-cell.json
python3 tempo.py solve examples/inspection-cell.json --json > inspection.proof.json
python3 proof.py examples/inspection-cell.json inspection.proof.json
python3 tempo.py compare examples/inspection-cell.json acquire 5
python3 -B -m unittest discover -s tests -v
```

示例单位为毫秒，所有边都跨一个迭代。上料→相机→上料一圈耗时 9 + 4 = 13，走两步，每步 13/2。给采集边换成 5 后，这一圈每步降至 9/2。压机与卸料联锁环每步耗时 (8 + 5 + 4)/3 = 17/3，现在成为瓶颈。完整系统仅快了 5/6 毫秒/步。[完整命令输出](evidence/demo.txt) · [基线证书](examples/baseline.proof.json)

## 同时有几处瓶颈，一条边还能增加多少延时？

```bash
python3 tempo.py families examples/twin-feedback.json
python3 tempo.py budget examples/inspection-cell.json stroke
python3 tempo.py budget examples/inspection-cell.json stroke --json > stroke.proof.json
python3 proof.py examples/inspection-cell.json stroke.proof.json
python3 tempo.py compare examples/inspection-cell.json stroke 10
python3 tempo.py compare examples/inspection-cell.json stroke 11
```

在双反馈示例中，每步周期为 4。传感器反馈可选 sample-A 或 sample-B 返回 ack，夹具另有自己的自环。两部分均达到周期极值。enable 和 send 两条边的势约束刚好取等，但它们位于紧边强连通分量之间，无法组成全部取等的有向环。`families` 列出所有临界边，按同一紧边强连通分量分组。平行边各保留一个 ID。[双反馈示例](examples/twin-feedback.json)

在检测工位的 stroke 边上，当前延时 8，最多可增加 5/2。若仅允许整数权，设为 10 时周期仍为 13/2。设为 11 时，stroke → unload → interlock 的平均权变为 20/3，已严格超过旧周期。数学阈值 21/2 允许分数，图输入仍是整数。预算命令只描述这条边从当前值开始增加时的结果。几条边同时增重须重新求解。[完整现场输出](evidence/v3-demo.txt) · [可复核的预算证书](examples/stroke.budget.json)

证书中的原始周期是 a/b。记边 e 从 u 到 v 的缩放松弛为 s(e) ≥ 0。一个经过 e 的简单环相当于 e 加上一条从 v 返到 u 的路径。取这些返回路径的最小松弛和 d，则边权的允许增量恰为 (s(e)+d)/b。任意环在增量达到该值前仍满足上界；最短返回路径给出取等环，再加任何正量就会严格超出旧周期。自环使用空返回路径。

独立验收器先核原图的上下界，再核一组以 v 为零点的距离标号 D：每条边 x→y 满足 D(y) ≤ D(x)+s(x,y)，从而任意返回路径至少花 D(u)；具名简单返回路径的实际花费必须恰等于 D(u)。它根据该路径上原始权重独立计算绝对阈值，复核最后安全整数、首个越界整数及越界见证环的精确均值。见证均值给出新周期的下界，实际新周期可用 `compare` 求得。

## 输入与接口

```json
{
  "nodes": ["A", "B"],
  "edges": [
    {"id":"out","from":"A","to":"B","weight":3},
    {"id":"back","from":"B","to":"A","weight":2}
  ]
}
```

节点和边 ID 各自在本集合内唯一，必须是非空、可打印的字符串。平行边用单独的 ID，自环有效。时间单位由调用方保持一致。负权表示相对约束偏移，物理延时应用可自行限定非负。要求每一对节点可相互到达，且至少有一条边。未知端点、浮点权、重复键、额外字段和无环单点都会给出错误。

`solve` 默认给出可读报告，`--json` 将证书写到标准输出。`compare GRAPH EDGE_ID WEIGHT` 临时将单边设为新的**绝对**权重，显示新旧两次求解及有符号差值。在 JSON 文件内直接改边也可重复求解并导出新证书。图输入及证书输入均可用 `-` 读取标准输入，复核时至多一项用 `-`。成功退出码 0，输入或证书错误退出码 2，诊断写到标准错误。

Python 设有十进制整数转换位限的版本会先按进程配置读取图。读入后，两个 CLI 根据节点数与最大绝对权重扩展本进程的派生数值位限，覆盖环总和、分子与生成的节点势。例：每边 4299 位、分子 4301 位的 12 点环可用默认配置导出并复核。若原始输入权本身超出解释器位限，可在两个命令前分别设置数值足够的 `PYTHONINTMAXSTRDIGITS`，例如 `PYTHONINTMAXSTRDIGITS=8000 python3 tempo.py solve graph.json`。

临界分量列表和单边预算均支持 `--json`。

## 手算两端的界

对报告中的分数 a/b，任意边 e 从 u 到 v 的缩放松弛量是 h(v) − h(u) − (b·w(e) − a)。若全图每条边的松弛量都非负，沿任意闭环把这些不等式相加，节点势抵消，得 b·总权 ≤ a·步数。再核对见证环边 ID 的方向、连续性和闭合性，以及该环 b·总权 = a·步数，两端相遇就能证明最优。

例中 13/2 的势为 feed=0，camera=5，press=3，release=0。acquire 边 (9) 的松弛为 5 − 0 − (2×9 − 13) = 0。quick-poll 边 (2) 的松弛为 5 − 0 − (2×2 − 13) = 14。`proof.py` 仅导入输入模型，逐边检查全部不等式。证书携带图内容 SHA-256，节点和边列表可重排。一个合法势可整体平移，见证环也可能不唯一。

## 算法与规模

以任意一个源点开始，Dₖ(v) 为恰好 k 步到达 v 的最大权和。前驱不可达时跳过。Karp 定理给出 maxᵥ min₀≤ₖ<n (Dₙ(v) − Dₖ(v))/(n−k)，只纳入有限项。由于原始权为整数，全部比较使用 Python 的整数与精确分数。将每条权改为 b·w−a 后，再也没有正环。从任意点以长度零、权零开始，松弛至多 |V|−1 轮，可在全图取得一个满足条件的势。临界环上的不等式必须全部取等，在紧边子图做迭代 DFS 找回边，就可恢复一条具名简单环。死端紧边可能存在。

求解需要 O(|V|·|E|) 次算术操作和 O(|V|²+|E|) 个存储单元，整数位长影响实际耗时。核验证书的算术部分为 O(|V|+|E|)，图指纹另排序节点和边。在原图求解后，紧边分量遍历为 O(|V|+|E|)，输出按名称排序。单边预算再做一次使用二叉堆的 Dijkstra，松弛非负，在含平行边的图上至多 O((|V|+|E|) log(1+|E|))。适于内存可容纳完整步长表的离线分析。证书只保证在给定边跨单迭代的模型下的最坏长期平均值。启停、缺料及非单位迭代偏移需另建模。

[立项与三项参照](PROJECT_BRIEF.md) · [版本与实测记录](evidence/versions.md)
