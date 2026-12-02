# 自测与迭代

## V0 · 独立手算方向

风险是交换 S12 和 S21 后错误地通过自循环测试。加入两个人工测量矩阵、两侧夹具及完整的前/后向传输。运行 `python -B v0.py` 得到 [原始记录](../evidence/v0.txt)，两组最大误差为 1.11e-16、2.08e-18。手算点没有同时具备两个非零 DUT 反射，必须继续用复杂夹具验证。

## V1 · 回到 Touchstone 文件

新增三文件 CLI、逐频条件检查、重新级联、原子发布结果目录、部分成功状态和行级解析诊断。加入外部 scikit-rf 网络、非互易夹具和两端均有反射的 DUT。六波激励样本使初版 10/10 点暴露残差超限，首点为 0.00309；[当次质量表](../evidence/initial-complex-diagnostic/quality.csv)。按链方程修正从 T22 恢复 S12 的符号。相同输入修正后最大重建误差为 3.38e-16，最大 DUT 误差为 5.98e-16。

```sh
python -B v0.py
python -B -m unittest -v
python -B fixture_peel.py examples/hand/measured.s2p examples/hand/left.s2p examples/hand/right.s2p --left-outer 1 --right-outer 1 --out run-hand
```

[自测结果](../evidence/v1-tests.txt) 包含 7 组测试及其子例，覆盖格式、端口翻转、独立读取、新目录保护、噪声/坏值/错频/阻抗错误、条件数与零传输失败。只比较了独立生成的已知目标，未用台架作校准验证。下一步优先检验深陷波在良好夹具中能否通过其他表示恢复，以区分测量通道不可辨识和单一链坐标失效。

## V2 · 修复陷波恢复并核对输入

独立评审提供了双侧匹配衰减器的解析反例。对两种外部单位激励，先从测量减去外侧反射并除以已知夹具传输，得到 DUT 出射波 B；内侧反射和直通激励给出 A。线性求解 DUT × A = B，去掉了测量通道上的除法和小数相减。默认阈值下复跑评审的计算，三频点均恢复，包含精确零正向传输，最大 DUT 面误差均为 5.56e-17 以内。断开夹具拒绝恢复。同路径修改字节触发输入指纹变化。测试含已知十点 DUT 的交叉检查和方向翻转。[三点原始输出](../evidence/v2-matched.txt) · [8 组回归](../evidence/v2-tests.txt)
