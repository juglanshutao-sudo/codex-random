# P02 V3 独立复验 · 同分端点与运动模型

**原反例已修复；本版本仍需修正一项半开速度窗判决。** 合成噪声主比较以及 V3 二次运动见证成立。新例中最大速度解可用闭式唯一确定，工具返回“排序未决”并丢失该解。

独立评审 A，未参加实现。本轮固定提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目树 `7ce9a6314a75ee95141717857f8e20e7c33cc276`。以 `git archive 7ce9a6314a75ee95141717857f8e20e7c33cc276` 解包，在该副本的项目根目录运行下述命令。V2 与 V3 共享本次冻结提交，阶段证据由该树内的前后样例与复算结果给出。

## 原意见与新增结果

运行 `python -B -m unittest -v`，11 项通过。逐项调用 `tach.fit` 核对 `examples/review-cases.json`。窄窗谷底左侧返回包含的下界，右侧返回不可达上界。κ=10¹² 的 V1 独立峰反例现正确返回负速度 −0.12245384852314689，似然差 1.2454902737036657，与独立高精度参照吻合；精确反射例正确返回两峰且差为零。

从 `evidence/quadratic-branches.json` 读取初速、加速度，按有理数计算 φ+vt+at²/2，八条轨迹在 0、3、8 刻度均给出 (1/8,11/40,21/40)，在第 4 刻度确有八个不同余角，且各轨迹首尾速度在窗口内。匀速轨迹与加速轨迹同读数构成一个零残差的反例。其结论依赖精确读数、指定限速及恒加速度族；实际噪声下的第四次读取可能无法区分接近的预测。V1 的 320 次/档强制决策比较来自仿真。既有采样时刻最大公约数的工作现已在 README 说明，三角剖面及编码器等价类的应用边界清楚。[Eyer 与 Bartholdi](https://aas.aanda.org/articles/aas/pdf/1999/04/ds1574.pdf) · [Li 等余数重建](https://www.eecis.udel.edu/~xxia/LiLiangXia.pdf)

```sh
python -B - <<'PY'
import json
from fractions import Fraction as F
from tach import fit
for k,c in json.load(open('examples/review-cases.json')).items():
    a=fit(c)
    print(k,a['status'],a['best_speeds'],a['gap_log_likelihood'])
branches=json.load(open('evidence/quadratic-branches.json'))['branches']
fourth=set()
for b in branches:
    v,a=F(b['initial_speed']),F(b['acceleration'])
    y=lambda t:(F(1,8)+v*t+a*t*t/2)%1
    assert [y(t) for t in (0,3,8)]==[F(1,8),F(11,40),F(21,40)]
    assert all(-F(1,2)<=v+a*t<F(1,2) for t in (0,8))
    fourth.add(y(4))
print(len(branches),len(fourth))
PY
```

## 新发现及复验门槛

```sh
python -B - <<'PY'
from tach import fit
for upper in (.0749999,.075,.0750001):
    r=fit(dict(times=[0,4,8],angles=[0,.25,0],window=[.05,upper],kappa=12))
    print(upper,r['status'],r['best_speeds'])
PY
```

输出依次为 `unique_peak [0.05]`、`unresolved_peak_order []`、`unattained_upper_limit []`。对上述真实输入，S(v)=exp(−8πiv)[2cos(8πv)+i]，所以 |S(v)|²=1+4cos²(8πv)。在 [0.05,0.075] 上，中点 0.0625 为谷底，两端同高且全部内部值更低。半开窗排除了 0.075，唯一可取最优速度因此是 0.05。这个例子在 κ=12 就出现，输入可按工具定义的十进制精确处理。代码会识别驻点所属分支的精确反射，却将这两个普通窗界当作不同类并在数值同分时拒判。

请对半开窗相同上确界的可取端点与排除端点按代数关系判定。修复后第二组应唯一返回 0.05，保留第一和第三组的现有判定，并复跑已修复的高 κ、反射及加速见证。此问题影响自定义窗口的判决，论文基础、预设主比较及 V3 动力学反例仍成立。
