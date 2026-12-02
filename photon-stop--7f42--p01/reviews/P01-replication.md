# P01 独立复现与反例审查

审查任务为 `/root/review_replication`，批次 20261201-7f42d6a9。首审版本 `9580ca95ecbbea14958a8a00cf356567782d260e`，问题复验版本 `4fcbc20f260cc8779c1b478985745b947cb1b69e`。在冻结源的私有临时副本上运行。环境为 Linux x86_64 6.18.64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。审查者未参与项目实现。

## 实际重跑

```sh
python -m unittest -v test_model test_entry
python probe.py
python experiment.py --out repro
python audit.py repro
python experiment.py --boundary reflect --out rereflect
python audit.py rereflect
python stability.py --main repro --out restability
python photon.py demo --family line --photons .5 --true-sigma 1.5 --factor 1.2 --seed 20 --partition holdout --out review-demo
python photon.py restore evidence/example-counts.npy --sigma 1.8 --exposure .5 --seed 84 --out realentry
```

三组复现目录的 CSV、GZIP、JSON 逐字节一致，NPZ 的全部键及各数组逐元素一致。两次审计各核对 864 个留出条件、1,188 条曲线、15,444 个候选记录。直接读取独立计数图（1,176 个光子）得到第 2 步；重造失效例得到第 64 步、NMSE 2.180860，oracle 第 3 步、NMSE 0.178191。按真实结构和光量分层的独立单位为图，三个核共用同一图及拆分。2000 次配对重抽样的结论条件于开发集锁定的 1、3、8 步。

## 反例与推断

对照锁定协议、原始开发和留出曲线，以及 Coakley 留出似然方法所针对的预测目标。以每种核宽分别使用开发曲线调校作额外反例，按光量 0.5、2、8 排列，三个核的最优步数组依次为 (1,2,6)、(1,4,10)、(2,6,12)。留出选择相对这些新基线的平均 NMSE 增幅分别为 3.818%、1.568%、4.366%。高估核组在原先共同基线上是 −3.899%。可见收益方向依赖基线，原协议公开了共同调校，主结果仍是三个预设判据支持两项、反驳一项。五拆分的 9.80% 改善属于同批图像上的探索结果。未用实测仪器数据验证。

## 两项中等严重度问题均已关闭

1. 在首审版把 `np.full((3,3), 1e308)` 存作 PSF，以 `np.full((8,8),10,dtype=np.int32)` 作计数图，运行 `python photon.py restore review-map.npy --psf review-k.npy --out overpsf`。有限正值求和溢出使 PSF 直流增益为 0，正的常量图被重建为零。反馈要求先按最大元素缩放再归一。复验在新副本重新运行相同命令，直流增益为 1+0j，64 个重建像素均等于 10。
2. 将 `np.full((4,4),2**60,dtype=np.int64)` 传给 `python photon.py restore review-big.npy --sigma 1.5 --out overcount`，首审版 JSON 总计为 0，训练数为负。建议按任意精度整数加总。修正后总数为 18446744073709551616，训练及验证相加严格相等，二者均为正。

**结论：通过复现审查。** 修正版再跑主实验与读表审计通过，summary.json 与归档逐字节一致；7 个回归检查通过。数值稳定性修复仅涉及真实文件恢复入口，此结论限于所述试验、假设和有限停止候选。
