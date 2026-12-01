# P04 · 复现、不可识别性与阈值附近数值边界

独立评审者 `/root/review_repro`，未参加项目实现。冻结代码 `e4e326d76a66d44fc018e87740d0f4fb6656240e`。在 Linux x86_64、CPython 3.12.14 上把冻结树单独复制到临时目录，从副本执行以下命令。判定仅适用于这个提交。

## 从合成温标到每窗估计

执行 `python -B -m unittest -v`、`python -B thermograph.py run --out reviewed`、`python -B audit.py`、`diff -qr evidence/v1/data reviewed` 均退出 0。八项测试通过，全部 1,260 个窗口和 3,780 行方法结果的四个数据文件逐字节一致。SciPy 1.17.0 审计的最大时长差为 4.2633×10⁻¹⁴ 分钟。H1 的 243 例中线性与前值保持分别胜 225 次和 18 次。H2 的 72 窗 × 3 种估计都给 0。

另对 40 分钟空窗内 5+6 sin²(πt/40) 曲线做独立中点积分。在 160、16,000、160,000 格下均得超温 20 分钟；恒温 5 对照为 0。两端相同，半差下界 10 分钟可复核。

## 可复现的反例

```sh
printf 't_min,temp_C
0,7.999999999999999
60,8.000000000000002
' > threshold.csv
python -B thermograph.py estimate threshold.csv --window 0 60 --threshold 8
```

二进制输入下，下端距阈值 2⁻⁵⁰，上端距阈值 2⁻⁴⁹，直线在 20 分钟穿越，严格超温应有 40 分钟。保形三次在两点时退化直线。实测前值保持 0、线性 40、PCHIP 44.451059115341124 分钟；从两点及阈值统一减 8 后，PCHIP 回到 40。这是数学上的温标平移不变性和两点退化校验，未暗示实际记录器可分辨这些温差。源码在比较前将大约 8 的基线加回，舍入丢失阈值残差。建议用相对阈值的残差符号定位交点，并用两点和三点的平移用例做回归。

判定：登记矩阵和不可辨识反例可复现；公开估算器的有限近阈值输入会出现时长偏差。V3 可把样本报告精度加入观测模型，输出量化区间对应的时长范围，区分算法的浮点误差与传感器的测量不确定性。

## 独立核验程序

在项目根目录把下列内容存为 `review_probe.py` 后运行 `python -B review_probe.py`。

```python
from math import sin,pi,nextafter,inf
from thermograph import estimate
for n in (160,16000,160000):
    width=40/n
    warm=sum(5+6*sin(pi*(i+.5)/n)**2>8 for i in range(n))*width
    print("midpoint bins",n,"warm minutes",warm,"minimax bound",warm/2)
for y in (0.,8.):
    below=nextafter(8.,0.)-y; above=nextafter(8.,inf)-y; threshold=8-y
    print("offset",y,[(m,estimate([(0.,below),(60.,above)],m,threshold,0,60)) for m in ("linear","pchip")])

```
