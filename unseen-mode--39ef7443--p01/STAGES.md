# 阶段记录

负责人 P01。本页记录实现与证据。独立评审另行归档。

| 阶段 | 实际执行及观察 | 证据 |
| --- | --- | --- |
| V0 | 正式扫描前冻结参数、三个点估计判据及失败标准。用独立探针种子 3901 复现 d=9、p=.35、q=.0001、N=1024 时 ESS/N=.978、k=−1.577、区域估计为零。重叠条件无标签但有 38 个跨区样本。常权重条件返回不确定。 | evidence/v0/preregistration.md、freeze.sha256、probe.py、probe.jsonl |
| V1 | 57 格 ×100 次重复，17,100 条逐臂记录。加入两观测量、三个估计器、独立直接 MC、配对变化区间。运行单元验证、独立上游 ArviZ API 对照、图形核看及第二次全扫描。两次全扫描的六个产物逐字节一致。 | results/study/，evidence/v1-tests.log、v1-run.log、v1-products.sha256、snapshots/v1.tar.gz |

复验命令可在项目根目录直接运行。

```bash
sha256sum -c evidence/v0/freeze.sha256
python -m evidence.v0.probe
OPENBLAS_NUM_THREADS=1 python -m unittest -v test_study
OPENBLAS_NUM_THREADS=1 python run.py --mode study --out /tmp/unseen-v1-independent
diff -qr results/study /tmp/unseen-v1-independent
sha256sum -c evidence/v1-products.sha256
```

V1 输入假设为已知参数的一维混合，100 次重复限制了极低风险估计精度。现有图只展开 d=9、p=.35、N=1024 的切面，CSV 覆盖全部条件。后续可在原始表上做诊断阈值敏感性分析，并重算配对预算的保护配额曲线。
