# P03 独立评审 · 组提交已有工作与模拟证据

评审人 `/root/review_sources`。比较对象由下表 SHA-256 锚定。`git hash-object PROPOSAL.md` 与 `git rev-parse 1c945ec:commit-window--18dc73--p03/PROPOSAL.md` 均返回 `7f563627725af0cbf1271142e6012e2361a9e373`。早期提交仅有提案及手算探针。

| 审阅文件 | SHA-256 |
|---|---|
| PROPOSAL.md | `f35202a822555299ae5cdd9fdc371eb5edc617f3b22b5ba73f79be4fc6a1349f` |
| commit_window.py | `5ee61619307667fbf09b90e20cd04823a9ad6488726770f7ccc6ba589894673f` |
| experiment.py | `451492b5838fa14056f19bc5a533e596c94d593b9cddaca18bdbc07a813ec7eb` |
| check.py | `8b2944cf5725fd97dd59910e5ab3321318e94930643731daf5de81e5b0d963b7` |
| results/matrix.csv | `4caf748f6568b81b074413cb06bb224fc5d7cab8b0fc89ad1309013556ebae86` |
| results/hypotheses.json | `f61af277c6ab775416fdc9effadf3f5d9c41303f0ea4952d2e153db10f8c9847` |
| README.md | `f8914fd0302ffe50085967e39b373b4d23ddc46a71bfdc65a0bff1553d0ab503` |

## 主要意见

1. **提案预先确定了检验方向，数值矩阵的事前选择欠缺证据。** 第 19–25 行规定 H1 必须同时严格减少 p99 和同步次数，H2 要在相同平均负载下找到一对严格逆序，也规定了四类负载。它没有列明 256 条事务、重复的记录大小模式、80/240/800 µs 固定成本、40/120/400 µs 窗口或确切到达时刻。数值首次见于实验代码。H1 的 17/36 与 H2 的六个见证可验证两个存在性命题；它们的占比不能估计某个生产工作负载的获益概率。建议在 README 保留全部格点，明确分开事前判据与实现选值；后续若要估计普遍性，可在独立冻结的设置上重复。[原提案](../PROPOSAL.md) · [参数和检验实现](../experiment.py)
2. **开篇的排序逆转漏写设备参数，读者容易关联到下表的 240 µs。** 从 `results/matrix.csv` 独立筛选发现，开篇 258→266 和 301→245 µs 只对应此例使用的固定成本 **80 µs**，逐记录成本 12 µs。将 80 µs 标在开篇即可精确复现该案例。对 240 µs 使用 40 µs 窗口，两种迹线的 p99 都下降，故参数定位会直接影响结论。[逐格原始指标](../results/matrix.csv)
3. **等待与合批的机制有直接的产品先例。** PostgreSQL 16 说明零延迟时前一轮同步也可积攒下一组，非零的 `commit_delay` 允许更多事务加入。MySQL 8.0 明确给出延迟与按事务数提前结束等待的参数。SQLite 原子提交 §3.7、3.10 展示了持久化同步成本，其回滚日志过程含多个同步，没有给单设备线性服务公式作标定。可验证的新增价值在于公开逐请求等待归因、同率不同到达形状的排序反例及可重播的本地账本。p99 属于模拟微秒，无法据此给出上述产品的调参值。[PostgreSQL §30.5](https://www.postgresql.org/docs/16/wal-configuration.html) · [MySQL 参数](https://dev.mysql.com/doc/refman/8.0/en/replication-options-binary-log.html) · [SQLite 事务步骤](https://www.sqlite.org/atomiccommit.html)

## 实际复核

运行 `python -B check.py` 返回以下原始输出并以 0 退出。校验从原始 CSV 重算 p99、确认时刻和批次账本，同时核对两条手算路径。

```text
72 policies × trace × cost cells, 7934 batches, 18432 confirmations; H1: 17 witnesses, H2: 6 reversals
Audited 72 cells, 18432 confirmations, two manual traces; all 9 regenerated artifacts byte-identical.
```

独立筛选矩阵使用 `csv.DictReader`，条件为 `setup_us == "80"`、`trace in {"smooth","burst8"}`、`policy in {"eager","deadline-40"}`。同为 256 个请求、384 条记录、观察窗 12,800 µs。

| 到达 | eager p99 / 同步次数 | deadline-40 p99 / 同步次数 |
|---|---:|---:|
| 平滑 | 258 / 104 | 266 / 103 |
| 八项突发 | 301 / 64 | 245 / 32 |

该四格同时给出 H1 的一个见证和 H2 的一个反例。三个窗口在突发轨迹上可以最终形成同一批次，把多个相同效果解释为多次独立验证会高估证据量。
