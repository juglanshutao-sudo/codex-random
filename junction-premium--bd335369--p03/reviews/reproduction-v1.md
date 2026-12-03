# P03 独立审查 · 复现与反例

批次 `20261202-bd335369`。审查人 `/root/research_reproduce`，2026-12-03 UTC。冻结提交 `d48e44cf2d92abd3c45cb44c0be852e6b7fa931c`。环境为 Linux x86_64、CPython 3.12.14。

从仓库根目录执行以下命令，进入冻结快照的独立临时目录。

```sh
review_dir=$(mktemp -d)
git archive d48e44cf2d92abd3c45cb44c0be852e6b7fa931c:junction-premium--bd335369--p03 | tar -x -C "$review_dir"
cd "$review_dir"
python -B junction.py family
python -B junction.py family --k 5 --h 4 --d 8 --ties many --save case.json
python -B junction.py solve case.json --svg case.svg --ledger case.csv
python -B junction.py solve examples/two-junctions.json
python -B junction.py scan --out replay
python -B junction.py verify
```

## 实跑结果

130 个案例输出与冻结数据、证书和图的 7 个同名文件逐字节相同。66 个规则图中 12 格溢价至少 20%，两组扰动分别为 15/32 和 1/32。五终端主例中 KMB/最优费用为 28/20，默认平局策略的最大样本为 48/28。项目验证另覆盖了 100 个稀疏图、100 次重命名及 5 个非法图。

用 Inkscape 1.4 渲染并打开五终端主图、重生成的价格网格和最大样本图。主图一边呈现 4 条标价 7 的边，另一边呈现 5 条标价 4 的边。网格 h=4、k=5、d=6/7/8 的显示分别为 20%/40%/60%，阈值框与表一致。最大样本图显示 48 对 28。两种最大值的 SVG 字节相同。

## 独立穷举与新边界

逐一枚举原图的全部边子集，从第一个终端沿子集边求可达集，所有终端可达的子集取权和最小值。此参照仅使用连接定义。五终端例枚举 32,768 个子集得 20；双接点例枚举 32 个子集得 9，单接点方法返回 null。

另构造四终端 A、B、C、D 和两接点 X、Y，边为 AX=2、BX=3、CY=2、DY=2、XY=4、AB=6、AC=9、BD=8、CD=5。全部 512 个子集的最小代价为 13，正常 `solve` 命令的 KMB 及精确算法同为 13，单接点方法为 18。全连接稠密图上的收益因而具有图族依赖性。再将均匀星形改为 k=4、h=3、d=6，`family --ties first` 与 `few` 返回 18/12，`many` 返回 12/12，完整复现了等距路径对差距的影响。

**关闭判据已满足。** 20% 门槛、按实际边计价和扰动计数均可重放，独立边子集枚举给出同一最优解代价，范围外反例和并列边界均与文中限定相容。复现与反例审查通过。
