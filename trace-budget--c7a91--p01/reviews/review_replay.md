# P01 独立复现与反例审查

审查任务为 `/root/review_replay`，项目号 `20261202-c7a91-P01`，受审提交 `3eae1b1edbdb47b8f86237b69e46b7c8ce402545`。用 `git ls-tree -r` 取得项目文件的 Git 对象哈希，逐文件用 `git hash-object` 验证后复制到独立临时目录。以下命令以该项目目录为工作目录。复现使用 Python 3.12.14、NumPy 2.3.5 和 Matplotlib 3.10.8，使用 SciPy 的项目运行在 1.17.0。

## 实验与逐项对照

在独立目录执行下列命令。主实验的 3,072 行在去除 `*_ns` 后与 `evidence/main/trials.csv` 全相同，六组摘要去除 `*_us` 后也相同。主图逐字节吻合。对角对照 96 行、24 和 96 次预算各 512 行的逐次误差及区间也匹配对应的 `evidence/{diagonal,budget24,budget96}/`。5 项单元测试通过。

```sh
python -m unittest -q
python run.py --out rep-main
python run.py --out rep-diag --orientation diagonal --spikes 0 0.25 256 --trials 32 --bootstrap 300
for q in 24 96; do python run.py --out "rep-$q" --budget "$q" --spikes 0.25 4 16 256 --trials 128 --bootstrap 1000; done
```

在 `docs/preregistration.json` 的条件下，弱尖峰误差比的下界为 11.9694，高于 1.25；强尖峰误差比的上界为 0.0140765，低于 0.75。主结论获得支持。对角方向中三个基线误差全为零，三组比值均正确记为 null。两种方法在每个主试验均消耗 48 列乘法。

## 独立核验与边界

对随机秩 r 投影 P，Hutchinson 每次 Rademacher 查询的条件方差为 2s²∑ᵢ≠ⱼPᵢⱼ²。均匀随机子空间下 E∑ᵢPᵢᵢ² = r(r+2)/(d+2)，于是解析相对 RMSE 为 √[2s²(r−r(r+2)/(d+2))/q]/(d+rs)。用 d=256、r=4、q=48 代入，两端分别为 0.000392484 和 0.0806947。直接读取原始表中 `hutch_rel` 列计算的经验值为 0.000394559 和 0.0811213。两次观测与理论之比均为 1.00529，符合在各强度重用探针和子空间的设计。

96 次预算时 s=4 的点比为 1.208，区间为 [0.987, 1.489]，包含相同误差。该预算上的交叉仅能按点估计描述。若修改文字，明确标出这一描述性限制，复测该区间和 s=16 的点估计 0.282。未发现能推翻两个登记端点的数值差异。独立解析核验仅覆盖基线，运行耗时仍依赖机器。
