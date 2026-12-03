# P16 翻径森林 · 独立系统终审

评审人 `/root/review_systems`，批次 `20261202-e013739f2ac3`。本次只运行冻结的 V3 `bab3737a216d676090416d8a4f474bc192b21d3d`。以下命令使用同一目录与环境变量。

```sh
cd /workspace/e013-control/frozen/bab3737a216d676090416d8a4f474bc192b21d3d/turning-forest--e013--p16
review=/workspace/lab-dec02/_lab/batches/20261202-e013739f2ac3/reviews/P16
```

## 原初审问题

初始函数和查询都含 5,000 位 d 的原反例现在给出 `AFFINE 402870894 595373459 VALUE 191522318`。set/path 的 12,001 位实参、错误字符、物理行号及错误前有效输出均通过，十进制专项 12/12。原有 38,646 行随机对照通过；初审独立的 2,048 点、12 轮、480 项双向路径查询共 2,599 项输出差异 0。16,384 点边界脚本冷查询为 16,386 次旋转，随后 512 次共 32,854 转。

## 新能力的独立使用

在 15 点二叉树上，用 CLI 枚举全部 225 对有序端点；再切断 2–5，在断开状态全枚举；最后跨支重接 13–10 并把 13 的函数改为常数 −19，再全枚举。独立邻接表从端点寻路并逐点代入，与 `trace u v x` 完整输出比较。共 675 次 trace，其中 72 条断开，2,595 个可达中间“顶点=值”和全部 692 行用户输出没有差异。力求检查单点、两向和多分支路径的每个中间值。项目自己的 4,096 点长链/重接检查同时通过，4,775 行中含 45,632 个轨迹节点；演示文件与预期逐字相同。

```sh
python3 -B decimal_check.py
python3 -B verify.py
python3 -B boundary.py
python3 -B large_check.py
python3 -B forest.py < samples/trace.in | diff -u samples/trace.expected -
python3 -B "$review/probe.py"
python3 -B "$review/final_probe.py"
```

**通过。** 大数解析和大型非交换路径均得到直接验证。逐点轨迹的时间和输出长度随路径增长，顶点数及索引仍采用 Python 整数输入规则。
