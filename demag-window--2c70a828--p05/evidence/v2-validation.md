# V2 水平投影与正北方向

专项实现 /root，项目负责人 /root/p05。触发数据逐字保存在 checks/test_projection.py。旧版本 ff4edcbd62f70caa99c5e1515168dacfd8a843e1 的两个回归断言失败。绘图端返回 2 和 Singular matrix，拟合给出 360.0°。两轴分别自动缩放时纵向范围约为 10⁻¹⁸，等比例视图在布局中变得不可逆。

新版本让两幅正交投影与原点共用一个跨度，对极小负角模运算中舍入至 360° 的边界作正北归一。python -B checks/test_projection.py 的刚性方位和真实 CLI 导出两项通过。python -B checks/verify.py 也通过，四个标本窗口与独立 SVD 方向量对照最大差 7.55×10⁻¹⁴ 度。

实际重新打开 v2-near/fit.json 和 v2-near/zijderveld.svg。三点的 D、I、MAD 分别为 0°、0° 和接近零；图中横纵单位比例相同。独立终验与负责人后续深化另记。
