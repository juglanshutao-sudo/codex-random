# P09 独立文献与假设复核 / V1

冻结提交 7b83916d22f6a7e4f4384ae38db2cd382d73b5cd。本人未参与实现。在快照副本运行 `python -B -m unittest -q` 5 项通过。`python -B ledger.py examples/pulse.json` 给出交叠总量 1/4，中心插值 7/25，中心证书 1/20，符合样例。

核查了 Ullrich 与 Taylor 第一篇中 conservative、consistent、monotone 为不同性质的论述，以及 Ullrich 等第二篇式 (11) 对源、目标重叠面积的定义、引理 1 附近对源单元完整划分的要求。本项目把面积改为区间长度的等域分片常数构造与两文相容。ESMF 命令行权重文档把归一化作为可选项；本实验完整覆盖，缺测遮罩和部分覆盖需要另一组假设。[Part 1](https://climate.ucdavis.edu/pubs/UT2015MWR.pdf) · [Part 2](https://climate.ucdavis.edu/pubs/UDJ2015MWR.pdf) · [ESMF](https://earthsystemmodeling.org/docs/release/ESMF_8_6_0/ESMF_refdoc/node3.html)

新的可证伪边界：取源界面 [0,1/2,1]，真场仅在 [1/4,1/2] 为 1，源平均 [1/2,0]，目标界面 [0,1/4,1]。在副本调用 `audit(source,target,u,'overlap')`，得目标平均 [1/2,1/6]、质量差 0；解析目标值为 [0,1/3]。同源平均无法辨识突变在源格内的位置。P1 建议将这种不对齐的方波纳入批量试验，分别展示精确质量和非零形状误差，现有方波全部对齐，对形状的 80 胜、0 败有明显选择效应。证书的 [0,1] 独立取值、相同覆盖域边界清楚；没有证据外推到不完整覆盖或高阶重构。

### V3 独立复验

冻结提交 27835f86a8662391ea3c4636178a7cc8f8b92ff2，复制到独立 V3 临时目录。执行 `python -B pulse_phase.py /tmp/p09-reviews/phases.csv` 及 `cmp`，原始 CSV 字节相同。交叠法 12 个对齐条件形状误差为零，84 个错位条件形状误差均正，96 个质量差全为零。另以标准库 Fraction 写直接积分：对 measurement-box 的 8 个端点组合，独立在每个目标中心从相邻源中心线性取值后按目标长度加权，减去源积分。最小为 −21/5，对应 (−3,−4,7)；最大为 −2/5，对应 (−1,3,2)，与 CLI 两个签名证书相同。V1 的文献适用边界已用负例量化，复核通过。
