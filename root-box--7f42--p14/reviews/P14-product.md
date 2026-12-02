# P14 · RootBox 独立产品实测

**V3 通过。** 外部精确消元核对了公开多项式例子的四个实根坐标投影；独立构造的 24 个临界值与篡改输入得到预期的判定。V1 可以交付自身无法重开的过大证书，V3 已在发布前拒绝此情况。

独立任务 `/root/review_systems/P14-product`。V1 修订 `1e5879f69233748e1358d1e1d0a77c2bda0316d9`；V3 修订 `12a1abeed770ee5eb4c61e29286fd8cd2d101021`。Linux x86_64、Python 3.12.14；独立代数参照 SymPy 1.14.0。私有副本分别为 `/tmp/system-review-p14`、`/tmp/system-review-p14-v3`。

## 方程、生成和异机交班模拟

```sh
python3 -B propose.py examples/published.json result-published.json
mkdir -p handoff
cp replay.py result-published.json examples/published.json handoff/
(cd handoff && python3 -I -B replay.py published.json result-published.json)
python3 -B -m unittest discover -s tests -v
python3 -B experiment.py review-measured
cmp evidence/v3/trials.csv review-measured/trials.csv
cmp evidence/v3/summary.json review-measured/summary.json
```

- 只将两个数据文件和 replay.py 放入独立目录，隔离模块搜索路径后重开。确认 4 个箱、可区分下界 4、A/B/C/D 均独立、无重叠。V1 单测 8/8、V3 11/11。两版固定实验分别与其归档原始 CSV、摘要逐字节一致。V3 共 172 条记录，病态混合族同 24 个条件从 direct 的 9 个通过提升到 combined 的 24 个；近根族两种方法均为 28/48，非实根反例两种均无证书。
- 查阅官方示例中的两条多项式和 18 个非奇异复解（含四个实解）的记录。用 SymPy 分别展开文档因式与 JSON 稀疏多项式，两项差均严格为零。进一步分别消去 x、y：`Poly(resultant(f,g,v),z).intervals(eps=Rational(1,10**24))`。两条结式各为 18 次，都恰有四个重数为一的实根隔离区间。逐箱比较有理端点，每个坐标投影均严格容纳唯一一个隔离区间；按坐标从小到大，四个箱的 x 序号是 0/1/2/3，y 序号是 3/2/1/0。投影核对补充而非取代箱内存在及唯一性的证明。[HomotopyContinuation.jl 认证示例](https://www.juliahomotopycontinuation.org/HomotopyContinuation.jl/stable/certification/) · [SymPy 实根隔离](https://docs.sympy.org/latest/modules/polys/reference.html#sympy.polys.polytools.intervals)
- 对照 `replay.py` 的逐项区间幂、求导、可逆性、范数收缩、严格自映和箱间距。判据是有理仿射固定点映射的压缩界。combined 先精确合并 AF 各单项式，再求导作区间包围；该结合保留方程零点及导数恒等式，可减少同项取消造成的包围过宽。验证器直接从原方程与见证重新计算各界。[区间认证方法背景](https://arxiv.org/abs/2011.05000)

## 独立阈值与文件篡改

独立构造 `F=(x,y)`、盒半径 (1/8, 1/16)、中心 (c,0)、矩阵 diag(a,1)，由定义手算并写入证书。第一维 q=|1−a|、映像中心 (1−a)c，半展宽 q/8，严格余量 1/8−|ac|−q/8；第二维映像为单点零。实验脚本使用 Fraction 和标准库 JSON，只通过子进程调用交付的 replay.py，不调用产品的 derive 来制造见证。分别选择 direct、combined，共 24 次。

| 改动 | 每种形式的重放 |
| --- | --- |
| c=0，a 为 2−2⁻⁸⁰、2、2+2⁻⁸⁰ | 依次 0、2、2，后两次明确报收缩失败 |
| a=0，中心在根上 | 2，奇异预条件矩阵 |
| a=1，c 为 1/8−2⁻⁸⁰、1/8、1/8+2⁻⁸⁰ | 依次 0、2、2，后两次严格包含失败 |
| a=1，c=0，候选邻域 1/8 或 1/8−2⁻⁸⁰ | 依次 0、2，闭邻域允许恰好接触 |
| 分别单改 q、margin[0] 或 image[0][1] 为 1/99 | 全部 2，显示与精确重算不符 |

`python3 /tmp/system-review-p14-v3/own_thresholds.py` 在 V3 副本内得到上述结果。既有测试另覆异序记录、指纹错配、跨候选挪用真证书、重根、近零残量假阳性、交叠及接触箱。

## V1 问题与修复

**中，合法输入曾生成无法交接的大证书。** 置 N=10²⁴⁰⁰，三条线性方程为 N·(2x+y+z)−1、N·(x+2y+z)−1、N·(x+y+2z)−1。为原点生成 400 个不同标签 r0…r399，所有点均相同。这是合规输入，可以证明许多箱，但下界仅为 1。`python3 propose.py large.json large-proof.json` 在 V1 成功处理 37,377 字节系统，写出 20,509,631 字节文件；`python3 replay.py large.json large-proof.json` 却返回 2，提示超 16 MiB 上限。建议在替换任何现存文件前检查实际编码大小。

对 V3 使用完全相同的系统和已有 14 字节输出，提议器返回 2 并提示拆分候选，旧输出保持原字节。按提示保留单个候选、用同一路径重试，生成和独立重放都成功，得到一个箱与一个实根下界。问题关闭。未进行工业规模求根器性能或复杂值认证验证。
