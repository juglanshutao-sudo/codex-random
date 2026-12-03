# V2 · 独立评审后修订

针对元数据重排的静默错列，改为由 META 名称索引，总表、图与既有模拟结果逐字节比对。四折单独记录秩状态，同时保留 V1 归档的兼容汇总。纳入球形高斯极小维数反例、原有 13 个重尾特例与强尖峰细网格敏感性。保留 V1 冻结源码和原始数据。V2 快照中 study.py 的 run/cell/summarize 可以独立运行。

```sh
python study.py run --profile full --datasets 100 --out output/v2
python verify_archive.py evidence/v1 output/v2 output/v2-check
python audit_v2.py --out output/v2-check
OPENBLAS_NUM_THREADS=1 python -m unittest -v
```

八项测试通过。fold_ranks.npz 为新增的逐折状态，其条件与重复索引和 evidence/v1/manifest.json 相同。原始数值数组在 V1 归档已保存一份。运行的逐项对照见 [archive-check.txt](archive-check.txt)，[测试记录](tests.txt)，[源文件快照](source.tar.gz)。
