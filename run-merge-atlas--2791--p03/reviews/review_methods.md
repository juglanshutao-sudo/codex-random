# P03 方法与实现独立评审 · V1

评审人 /root/review_methods，未参与实现。提交 e5da26a49da4fc56c880977007d8d9c8a6cb3a7f，项目树 4db59171fa047ba280be1ed731907ea6c7aeece7。使用从冻结归档独立复制的 /tmp/lab2791-methods 工作目录，Linux x86_64、CPython 3.12.14。

## 实际复算

`python3 -B reproduce.py --check` 原样重建并逐字节匹配 6 份产物（含 Canterbury 的实际磁盘归并）；`python3 -B -m unittest -q` 共 6 项通过。源码 atlas.py 对两种计划采用相同 fan-in、相同原始段并计入最终输出，不计入原段生成。相邻批次有同步层，最短优先允许重排；不同层数与写量得到分别标注。运行方式与 PostgreSQL 真机 I/O 存在已披露的差别。

另以与 subset DP 和 Kraft profile 均不同的正向操作枚举复核：n 从 1 到 6，权长为 0/1/2 的非降序多重集，k 取 2/3/5，共 249 例。由活跃节点的 (长度, 高度) 状态出发，逐次枚举 2…k 个子节点，生成 (长度之和, 最大高度+1)，累加本次输出长度，按最终高度取最小开销，再核每个预算。249 例所有预算与 frontier 一致，包括全零、等权与 k>n。

## 物理凭据复核范围

以下命令在冻结版可复现。先生成的最短优先实测逐步写入为 [3,13]，总 16，终长 13，SHA-256 为 f6235afc6f8f9b19e917eb3ec9eb961cdcbacc8096e97e27a3a78c2e9a2cc45e。

```sh
python3 atlas.py plan --fanin 3 --disk 3 1 7 2 > a.json
python3 - <<'PY'
import json
r = json.load(open("a.json"))
r["disk"]["shortest"].update(written=1, sha256="Z")
with open("altered.json", "w") as f:
    json.dump(r, f)
PY
python3 atlas.py verify altered.json
```

最后一项返回 0，输出 `{"verified": true, "budgets_checked": 4}`。现有 verify 校验理论策略与高度证书，对随文件附带的 disk 字段没有任何检查。若把此结果看作同时验证磁盘凭据，就会接受自相矛盾的总字节数和摘要。磁盘生成时核验实际文件的代码有效，本问题在事后交换 JSON 时出现。

理论结果通过；全文件复核性需修正。V3 应分别报告理论证书与磁盘凭据复核结果，核对逐步字节与树、总和、终长以及两份摘要，并可用小型输入重跑物理归并进行更强复核。工程研究还可比较同一深度预算下的顺序/自由调度，分开重排权与树形收益。
