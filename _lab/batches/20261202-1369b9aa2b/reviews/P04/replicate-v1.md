# P04 · V1 独立复现与反例评审

评审人为 /root/replicate，独立于项目作者。代码冻结提交 `f51c2802915a35db5a198af4079f8c8f1729fbdf`，项目树 `a2b5c8a35f5060723ed7bcdb4aff7637beee8553`。使用 Linux 6.18.64 x86_64、CPython 3.12.14、NumPy 2.3.5。复核在仅解包项目树的临时目录完成。

4 项测试通过，126 项实验账本和汇总逐字节重现。独立实现使用有理数约分，在约分后分母上的幂余数函数图中用 Floyd 双指针找最短尾部与环长。另测 1,200 项随机和 12 项边界，含基数 36、零、±10¹⁸ 分子、−100000 分母及 99991 素数，全部吻合。短流共享缓存的 walk/order 为 56/155，混合为 1927/435，密集为 865/802；关闭密集缓存后为 5328/2304。

**反例及成本解释。** 将完全相同的十项混合查询逆序，共享算法总成本差仍是 −1492，但每个前缀均由求阶法领先，原本第 7 项的累计交叉消失。保持原顺序，试除取余单价从 1 改为 4，首次翻转延至第 8 项；改为 16 则不再翻转，最终成本差为 +353。其余事件权重保持 1。单位模型与固定查询顺序限定了原预测；日志足以重加权。建议直接给出权重敏感度区间、等式边界与冷启动/热查询的分项成本，清楚区分形状一致和性能优势。未测量实际机器耗时。

## 重跑

从仓库根目录执行。独立核验脚本及本次执行记录见 [核验程序](replicate-oracle.py) 和 [原始输出](replicate-evidence.txt)。

```sh
r="$PWD/_lab/batches/20261202-1369b9aa2b/reviews/P04"
d=$(mktemp -d)
git archive a2b5c8a35f5060723ed7bcdb4aff7637beee8553 | tar xf - -C "$d"
cd "$d"
python3 -B -m unittest -v
python3 -B experiment.py > replay.jsonl
cmp evidence/v1-experiment.jsonl replay.jsonl
python3 -B "$r/replicate-oracle.py"
```
