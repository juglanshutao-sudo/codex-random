# P03 该留几张座 · 独立复现评审 C（V1）

工单为 20261202-cfd2505b6a-P03，评审者为 /root/research_repro。冻结提交 5690790d471090cf5cacc7402bccd34859efb46e。Linux x86_64、Python 3.12.14、Matplotlib 3.10.8。全部重跑在冻结归档副本完成。

## 原始数据与收益

```sh
python fare_hold.py
python fare_hold.py cases/same-mean.json --json
python fare_hold.py cases/tie.json
python fare_hold.py cases/zero.json
python prototype.py
python experiment.py --out reproduced
python figure.py --data reproduced --out c-figure.png
python reviews/repro_c_checks.py
```

默认淡旺策略保护 (0,8) 席，真期望收入 26。真实最佳固定收入 40，真实最佳分状态收入 46，信息价值 6，条件错设代价 20，净增为 −14。curves.csv、shape_grid.csv、signal_grid.csv 与 summary.json 均按字节复现。重绘图与原图共同 SHA-256 为 b4dccd911c13029770699a3ae97142cf655385e50cd4382df0674f5ae4ffe9c3。

独立复核将二项需求展开为 256 种等机会的零一序列，以每一情形实收票价精确重算各保护量收益。378 行的保护量、预测政策真收益和后悔值全部吻合。对 441 个信号组合直接用淡旺态的两条收益直线枚举 0 至 8 席，逐行核对两态动作、固定及条件上界、毛价值、代价和净增，也全部吻合。

## 用户输入边界

容量 8，票价 6 和 10。一个状态权重为 1，truth 为 {"8":1}，forecast 的 JSON 文本为 {"0":1,"8":9,"8":1}。附带脚本写入原始文本再调用正式 CLI。冻结版退出 0，按末项保留 1，保护 0 席，真收益为 48。如果将两个需求为 8 的权重明确合计为 10，保护量为 8，真收益为 80。录入同一需求两次容易导致行动改变，且到达 distribution 的对象已经丢失早先的权重。

有限研究的两组网格通过。建议在 JSON 解码时拒绝重名字段，使有重复需求的输入获得明确错误，并保留合法整数、小数及分数权重。发布数据中各字段均可正常复现。
