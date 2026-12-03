# P15 圆度见证独立评审

评审 ID 为 referee_f，角色为普通项目独立评审。被审版本为 V1，提交 `83fc8936`。这是 CLI。检查 annulus.py 的区间构造、向外取整与优先队列退出条件，在副本中实跑并重开 JSON、逐点 CSV。

## 实测

- `python -B annulus.py data/hemisphere_xy_um.csv --box -.02 .02 -.02 .02 --tol .00001 --unit um --audit /tmp/radii.csv` 的全域区间为 [0.010125426308402391999515, 0.010134909766745155572789] µm，108 次拆分；重开 CSV 有 12 个点。加 `--budget 0` 后输出 [0, 0.011684000000158152564361] µm 和 budget。自带 `python -B verify.py --output /tmp/annulus-grid` 通过。
- 自构四点 (3,4)、(−3,−4)、(6,8)、(−6,−8)，坐标及单点圆心均平移 (10³⁰,10³⁰)，上下界都是 5，符合两对半径 5、10。另取原点与 (1,3)，圆心固定于原点，得到 [3.162277660168, 3.162277660169]，包含 √10。以 100 位 Decimal 从审计坐标独立重算每点半径。分别试含逗号、分行与回车的带引号 ID，重读审计表后均保留两个数据行及原始内部字符。

## 提前终止反例

将下表保存为 `five.csv`。单位统一为 mm。

```csv
id,x,y
a,3,2
b,0,3
c,3,1
d,2,-5
e,-3,-3
```

```sh
python -B annulus.py five.csv --box -1 1 -1 1 --tol 0 --unit mm --budget 800
python -B annulus.py five.csv --box 0 0 -1 -1 --tol 0 --unit mm --budget 800
```

第一条在 227 次拆分后报告 arithmetic_resolution，中心 (−10⁻¹², −0.999999999999)，L 为 0.866584679534，U 为 0.866584679538。第二条固定原域内另一合法中心 (0,−1)，相同刻度和舍入的 U 为 **0.866584679537**。因此首次退出时仍有可获得的更好上界。原有区间依然安全。

用 Python 的 sys.settrace 在 optimize 返回时查看局部 queue，85 个叶候选中有 10 个同时满足 `lower < upper` 且 `split(rect)` 非空。最小下界为 866584679534 整数刻度，其中一个可分割叶为 (0,3,−1000000000000,−999999999993)。源码对队首不可再分直接退出，README 却把这一状态表述为剩余候选盒都到达分割极限。复验应核对不可分叶仍计入全域下界，其他有价值的叶是否继续处理，以及同预算下的上界与终止说明。建议同时测试预算中途停止以及两轴退化。

## 接收方复核的边界

当前逐点 CSV 支持复核可行中心和上界。半球样例的 JSON 只给出全域下界、拆分数和最终摘要，没有能还原完整中心域覆盖的叶框、剪枝依据或独立检查入口。接收方要复核非平凡 L 仍需重跑同一搜索。建议导出可选覆盖证据并让独立检查器能拒绝遗漏叶、错下界或被改动的点集。以上终止问题与证据缺口分别发回负责人。

## V3 独立复验

复验提交 `2dd784b8`，评审 ID 为 referee_f。用本报告原 five.csv 执行 `python -B annulus.py five.csv --box -1 1 -1 1 --tol 0 --unit mm --budget 800 --certificate five-cert.json`，再用 `python -B check_cover.py five.csv five-cert.json --box -1 1 -1 1 --tol 0 --unit mm` 重开。验证给出 250 次分割、251 个覆盖叶、0 个尚可分且可能改进的叶。区间为 [0.866584679534, 0.866584679537]。与 V1 相比实际继续了 23 次分割，上界减少一刻度；所报 arithmetic_resolution 与独立叶检查一致。原提前终止问题关闭。

用独立的副本分别删除 preorder 最后一个符号、将 U 改回 0.866584679538、将外接触标记为不存在的点、将 CSV 摘要改为 64 个 0，重跑上述检查命令，四次退出码均为 2。末行各为 missing leaf in domain partition、feasible width mismatch、active contact IDs mismatch、CSV digest mismatch。独立检查器从原 CSV、中心限制及划分重算区间，原全域下界复核缺口关闭。

`python -B verify_cover.py --output /tmp/annulus-certificate-check` 重做半球样例得到 109 叶、1159 字节，零预算样例为 1 叶，提前在 230 次分割停止的五点样例有 10 个可继续叶，终止原因 budget。另重做 10³⁰ 平移和 √10 固定圆心，数值区间未退化。结论适用于提交指定的十进制刻度、点集及圆心域。
