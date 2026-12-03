# 方法与实现独立初审

评审人 /root/research_methods，2026-12-02 UTC。评审版本 f8637cbe2dc1930c0a4065cb5dd2dfa02cf599bc。核对项目内 16 个冻结文件的 Git blob 哈希，复现在 /tmp/c42-method-frozen 的独立副本。Linux x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0，OPENBLAS_NUM_THREADS=1。只签方法与实现，未参与研发。

## 结论

低阶收敛与均匀网格的主结论可复现。程序先对完整单元积分、集总再消去固定边界，按同一个广义本征问题比较三种质量方案。网格、频率、模式排序、误差单位一致。三种扰动、三个权重均保存全谱，固定第 2 模态的阶数有独立低波数展开支持。此处为确定性计算，无训练样本或留出集。Ainsworth 与 Wajid 的低波数论点由离散符号对照，Wess 的集总步骤可审计。Langtangen 的时空误差不属于本实验的量。本次初审保留一项需修正的自定义网格数字可靠性问题。

## 独立运行

从冻结项目目录运行：

```sh
export OPENBLAS_NUM_THREADS=1
python -B verify.py
python -B lab.py study --out ../p01-run
cmp evidence/study/measurements.csv ../p01-run/measurements.csv
python -B lab.py spectrum --elements 3 --epsilon .1 --out ../invalid-odd
```

6 项检查通过，1584 个模态值逐字节一致，27 个阶数。奇数单元配非零交替幅度返回 2，错误为 `an alternating mesh requires an even number of elements`。

## V2 应验收的修正

正坐标严格递增也能造成低阶频率失真。设置 `[0,0.25,0.5,0.5000000000000002,0.75,1]`，中间小段恰为二进制 2⁻⁵²，选择集中质量。用 CLI 保存该数组到节点文件后运行：

```sh
python -B lab.py spectrum --nodes ../stiff.json --speed 1 --weights 0 --modes 1 --out ../stiff-results
```

V1 返回 0，报告频率 0.3566544527151885 Hz、相对连续解误差 −28.66911%、缩放残差 1.1102230246251622e−16。独立从坐标重装刚度与对角质量，用 mpmath 1.3.0、85 位十进制精度求最小根，得到 0.4872476792022163 Hz，双精度离散频率误差达到 26.80%。复算参考如下（用二进制浮点值传入 mpmath，与 CLI 接收的坐标逐位相同）：

```python
import mpmath as m
m.mp.dps = 85
x = list(map(m.mpf, [0.,.25,.5,.5+2.**-52,.75,1.]))
h = [b-a for a,b in zip(x,x[1:])]
K = m.diag([1/a+1/b for a,b in zip(h,h[1:])])
for i in range(len(h)-2):
    K[i,i+1] = K[i+1,i] = -1/h[i+1]
S = m.diag([1/m.sqrt((a+b)/2) for a,b in zip(h,h[1:])])
print(m.sqrt(m.eigsy(S*K*S,eigvals_only=True)[0])/(2*m.pi))
```

同一网格将小段换成 2⁻⁴⁸，双精度误差仍为 +0.663%。只检查特征值为正和残差很小会放行这两例。建议针对局部尺度跨度或小根可分辨性给出可见状态；可拒绝此类异常网格、标记该模态不可靠，或提供能通过独立基准的算法。验收要同时保留正常自定义样例和常规预置表，异常例不得静默给出可信度与正常样例相同的数值。

## V3 深化

对固定每波长单元数的高模态，给交替网格的两个独立分支计算预测或区间，逐一核对带缘附近序号 47、48、49。这样可区分周期网格导致的真实带缘变化和病态算例引入的代数误差。
