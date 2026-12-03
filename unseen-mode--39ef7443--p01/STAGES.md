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

### V2 · 行身份与数值边界

增加五组回归检验，先在旧实现复现异常，再改汇总，使每格的三臂按 rep 对齐并与计划重复编号逐一核对。显式拒绝未预期的格、臂、重复编号、重行或缺行。模拟与档案重建均从运行配置取得计划重复次数，可发现三臂同时丢失最后一次重复。单条件间距在进入模拟前限制为 [0.001, 100] 个标准差，以约束双精度逐点余弦相位误差。上下界逐点与长双精度计算的偏差均在 2e−11 以内（测试点见 test_integrity.py）。

```bash
OPENBLAS_NUM_THREADS=1 python -m unittest -v
python reaggregate.py results/study --out /tmp/unseen-rebuild
cmp results/study/summary.csv /tmp/unseen-rebuild/summary.csv
cmp results/study/paired.csv /tmp/unseen-rebuild/paired.csv
```

[失败复现](evidence/v2/regression-before.log)、[修复后 13 个测试](evidence/v2/tests.log)、[两张表逐字节复核](evidence/v2/reaggregate.log)、[源码摘要](evidence/v2/source.sha256)。[冻结 V2 源码](snapshots/v2-src.tar.gz) 可搭配 V1 冻结数据复跑。

### V3 · 阈值敏感性与反例

由原始记录重算 6 个误差界 × 4 个 ESS 下限，共 58 个条件、三种估计器、两个函数和两臂，得到 16,704 条可核对分母的统计。新增网格外弱峰 400 次完整重复并同独立评审脚本交叉核验。所有冻结口径均与原汇总一致。读者可将自己的归档交给 sensitivity.py，并指定想看的 1–4 个面板。已打开核看归档四面板和弱峰单格图。[V3 分析设计](evidence/v3/design.md) · [逐条评审回应](docs/reviews/AUTHOR-RESPONSE.md) · [源码校验和](evidence/v3/source.sha256) · [产物校验和](evidence/v3/products.sha256)。

独立参考生成器得到 352/400 次无标签，其中没有一次越过 .075。以不同随机数次序复现了弱峰情况下“无访而低于绝对误差界”的反例。新条件 d=7、p=.21 的解析积分与数值积分最大偏差为 1.11e−16。[复核脚本结果](evidence/v3/weak-recheck.log) · [积分复核](evidence/v3/literature-recheck.log)。

在标记版本前重新执行了 16 个测试、正式 57 格模拟以及新阈值审计。正式模拟六个产物与 V1 全部逐字节一致；阈值审计三份产物两次运行亦逐字节一致。[测试输出](evidence/v3/tests.log) · [重跑输出](evidence/v3/rerun.log)。

```bash
sha256sum -c evidence/v3/source.sha256
sha256sum -c evidence/v3/products.sha256
OPENBLAS_NUM_THREADS=1 python -m unittest -v
OPENBLAS_NUM_THREADS=1 PYTHONPATH=. python docs/reviews/repro-v1-check.py results/weak-mode
OPENBLAS_NUM_THREADS=1 python docs/reviews/literature_probe.py .
```
