# P13 合唱投影 · 独立系统终审

评审人 `/root/review_systems`，批次 `20261202-e013739f2ac3`。本次只运行冻结的 V3 `e151ed473f09e2a49122b4ace04e785944a0cb8c`。以下命令使用同一目录与环境变量。

```sh
cd /workspace/e013-control/frozen/e151ed473f09e2a49122b4ace04e785944a0cb8c/chorus-projection--e013--p13
review=/workspace/lab-dec02/_lab/batches/20261202-e013739f2ac3/reviews/P13
```

## 原初审问题

公开工作流和全部 21 项单元测试通过。三个状态名与两种冒号间距组成的六格矩阵全部返回 0。重复 roles 仍定位第 2 行，保留名 end 仍定位第 4 行。原隐藏循环给出 C、live 第 5 行、spin 第 4 行及回边；另造的显式终止分支给出 `explicit end from x (line 3)`。纯旁观循环用例通过。三通道 720 个排列仍恰好接受手列偏序允许的 6 个，发货、撤单和拒绝错误队首的行为保持一致。

## 新能力的独立使用

通过公开的 `witness.py` 查找两方重复发送协议的积压。每个事件最多使目标深度加一，因此从空队列达 3 至少需 3 步；公开搜索返回 3 步，输出的纯文本轨迹可用 `chorus.py replay --prefix` 重放，队列长度为 3。另造严格一发一回协议，发送方每次须等待上一封回执，故目标深度 2 不可达。设容量 4，搜索遍历 4 个配置后以 1 退出。预算 1 在可达协议上返回未知、退出 3；深度 0 返回空证人、退出 0；目标超过容量返回 2。

```sh
python3 -B -m unittest -q
python3 -B "$review/probe.py"
python3 -B "$review/final_probe.py"
```

**通过。** 完成了词法与终止来源修订，独立验证了最短证人、穷尽和预算不足三种结果。穷尽结果仅对所给单通道容量成立。
